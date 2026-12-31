import numpy as np


def time_evolution_and_constants(
    t: float,
    accumulated_phase: float,
    num_constants: int = 6,
) -> complex:
    """Computes the physics time-evolution factor multiplied by a truncated

    product of time-varying creation constants prod_{m=1}^{M} C_m(t).
    """
    u_t = np.exp(-1j * accumulated_phase)

    # Creation constants kept near 1.0 so the product stays numerically bounded
    c_prod = 1.0
    for m in range(1, num_constants + 1):
        c_m = 1.0 + (0.12 / m) * np.sin(0.6 * t + m * 0.9)
        c_prod *= c_m

    return u_t * c_prod


def unknown_force_functional(phi: np.ndarray, t: float) -> np.ndarray:
    """Represents the unknown force functional F_unk[phi, t] driving the cycle."""
    return np.sin(1.4 * phi + 0.8 * t) + 0.35 * np.cos(0.9 * phi**2 - 0.5 * t)


def infinite_differential_force_cycle(
    phi: np.ndarray,
    t: float,
    max_order: int = 4,
    h: float = 1e-3,
    prev_feedback: float = 0.0,
) -> np.ndarray:
    """Applies a truncated differential operator sum_{k=0}^{K} alpha_k(t) d^k/dphi^k

    to the unknown force functional, with feedback from the previous step.
    """
    rng = np.random.default_rng(137)
    phases = rng.uniform(0, 2 * np.pi, size=max_order + 1)
    freqs = rng.uniform(0.4, 1.9, size=max_order + 1)
    amps = np.array([1.0 / (k + 1.0) for k in range(max_order + 1)])

    # Modulate weights slightly by the previous force-cycle feedback
    alphas = amps * np.sin(freqs * t + phases + 0.15 * prev_feedback)

    stencil_radius = max_order + 2
    offsets = np.arange(-stencil_radius, stencil_radius + 1) * h
    phi_grid = phi[:, None] + offsets[None, :]

    f_grid = np.array(
        [unknown_force_functional(col, t) for col in phi_grid.T]
    ).T

    center = stencil_radius
    current_deriv = f_grid.copy()
    result = np.zeros_like(phi, dtype=float)

    for k in range(max_order + 1):
        if k > 0:
            current_deriv = np.diff(current_deriv, axis=1) / h
            trim = current_deriv.shape[1] // 2
            val_at_phi = current_deriv[:, trim]
        else:
            val_at_phi = current_deriv[:, center]

        result += alphas[k] * val_at_phi

    return result


def algebraic_solution(x: np.ndarray, t: float, depth: int = 8) -> np.ndarray:
    """Constructed time-dependent algebraic solution S_alg(x, t) via a truncated continued fraction."""
    a_n = lambda n: 1.4 + 0.3 * np.cos(0.5 * t + n * 0.7)
    b_n = lambda n: 0.3 + 0.15 * np.sin(0.8 * t - n * 0.5)

    val = a_n(depth) + 0.15 * x
    for n in range(depth - 1, 0, -1):
        val = a_n(n) + b_n(n) / (val + 1e-6)

    return (1.0 + 0.4 * np.sin(0.7 * t + x)) + b_n(0) / (val + 1e-6)


def future_outcomes_product(
    t: float,
    num_future_steps: int = 8,
    dt_step: float = 0.25,
) -> float:
    """Truncated forward-time product prod_{j=1}^{M} K_j(t + delta_t_j)

    representing the expanding chain of future unknown outcomes.
    """
    outcome_prod = 1.0
    for j in range(1, num_future_steps + 1):
        t_future = t + j * dt_step
        k_j = 1.0 + (0.1 / np.sqrt(j)) * np.cos(1.1 * t_future - j * 0.45)
        outcome_prod *= k_j

    return outcome_prod


def simulate_omega(
    t_max: float = 10.0,
    dt: float = 0.05,
    grid_points: int = 11,
    num_constants: int = 6,
    max_order: int = 4,
    depth: int = 8,
    num_future_steps: int = 8,
):
    """Runs the simulation and prints time snapshots of Omega(t -> infinity_+)."""
    x = np.linspace(-2.0, 2.0, grid_points)
    phi = np.linspace(-1.5, 1.5, grid_points)
    times = np.arange(0.0, t_max + dt, dt)

    accumulated_phase = 0.0
    prev_feedback = 0.0
    mid = grid_points // 2

    print(
        f"{'t':>6} | {'Re(Omega[mid])':>14} | {'Im(Omega[mid])':>14} | {'|Omega| mean':>12} | {'Future Prod':>11}"
    )
    print("-" * 69)

    for idx, t in enumerate(times):
        if idx > 0:
            omega_prev = 1.1 + 0.45 * np.sin(0.75 * (t - dt))
            omega_curr = 1.1 + 0.45 * np.sin(0.75 * t)
            accumulated_phase += 0.5 * (omega_prev + omega_curr) * dt

        part_1 = time_evolution_and_constants(
            t, accumulated_phase, num_constants=num_constants
        )
        part_2 = infinite_differential_force_cycle(
            phi,
            t,
            max_order=max_order,
            prev_feedback=prev_feedback,
        )
        s_alg = algebraic_solution(x, t, depth=depth)
        k_prod = future_outcomes_product(
            t, num_future_steps=num_future_steps
        )
        part_3 = s_alg * k_prod

        omega = part_1 * part_2 * part_3

        # Feed mean magnitude back into the next step's unknown force differential cycle
        prev_feedback = float(np.mean(np.abs(part_2)))

        if idx % 20 == 0 or idx == len(times) - 1:
            print(
                f"{t:6.2f} | {omega[mid].real:14.5f} | {omega[mid].imag:14.5f} |"
                f" {np.mean(np.abs(omega)):12.5f} | {k_prod:11.5f}"
            )


if __name__ == "__main__":
    simulate_omega()
