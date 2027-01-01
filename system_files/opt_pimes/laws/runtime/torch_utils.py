import torch


def prepare_cosmic_inputs(
    kp_norm=0.0,
    dst_norm=0.0,
):
    """
    Returns
    -------
    Tensor (1,2)

    [Kp_norm, Dst_norm]
    """

    return torch.tensor(
        [[kp_norm, dst_norm]],
        dtype=torch.float32,
    )
