import numpy as np

try:
    import torch
except ImportError:
    torch = None


class RuntimeValidator:
    """
    Validation layer for runtime inference inputs.

    This class performs fail-fast validation before the model
    executes inference.
    """

    EXPECTED_TENSOR_SHAPE = (3, 128, 1440)
    EXPECTED_PRIOR_SHAPE = (1, 360)
    EXPECTED_COSMIC_SHAPE = (1, 2)

    @staticmethod
    def _shape(obj):
        if hasattr(obj, "shape"):
            return tuple(obj.shape)
        raise ValueError("Object has no shape attribute.")

    @staticmethod
    def _is_float32(obj):
        if torch is not None and isinstance(obj, torch.Tensor):
            return obj.dtype == torch.float32

        if isinstance(obj, np.ndarray):
            return obj.dtype == np.float32

        return False

    @staticmethod
    def _has_nan(obj):
        if torch is not None and isinstance(obj, torch.Tensor):
            return torch.isnan(obj).any().item()

        return np.isnan(obj).any()

    @staticmethod
    def _has_inf(obj):
        if torch is not None and isinstance(obj, torch.Tensor):
            return torch.isinf(obj).any().item()

        return np.isinf(obj).any()

    @classmethod
    def validate_tensor(cls, tensor):
        if cls._shape(tensor) != cls.EXPECTED_TENSOR_SHAPE:
            raise ValueError(
                f"Invalid runtime tensor shape: "
                f"expected {cls.EXPECTED_TENSOR_SHAPE}, "
                f"got {cls._shape(tensor)}"
            )

        if not cls._is_float32(tensor):
            raise ValueError("Runtime tensor must be float32.")

        if cls._has_nan(tensor):
            raise ValueError("Runtime tensor contains NaN.")

        if cls._has_inf(tensor):
            raise ValueError("Runtime tensor contains Inf.")

        return True

    @classmethod
    def validate_prior(cls, prior):
        if cls._shape(prior) != cls.EXPECTED_PRIOR_SHAPE:
            raise ValueError(
                f"Invalid prior shape: "
                f"expected {cls.EXPECTED_PRIOR_SHAPE}, "
                f"got {cls._shape(prior)}"
            )

        if cls._has_nan(prior):
            raise ValueError("Prior contains NaN.")

        if cls._has_inf(prior):
            raise ValueError("Prior contains Inf.")

        return True

    @staticmethod
    def validate_station_id(station_id):
        if station_id is None:
            raise ValueError("Station ID is None.")

        if torch is not None and isinstance(station_id, torch.Tensor):
            if tuple(station_id.shape) != (1,):
                raise ValueError(
                    f"Invalid station_id shape: {tuple(station_id.shape)}"
                )

        return True

    @classmethod
    def validate_cosmic(cls, cosmic):
        if cls._shape(cosmic) != cls.EXPECTED_COSMIC_SHAPE:
            raise ValueError(
                f"Invalid cosmic input shape: "
                f"expected {cls.EXPECTED_COSMIC_SHAPE}, "
                f"got {cls._shape(cosmic)}"
            )

        if not cls._is_float32(cosmic):
            raise ValueError("Cosmic input must be float32.")

        if cls._has_nan(cosmic):
            raise ValueError("Cosmic input contains NaN.")

        if cls._has_inf(cosmic):
            raise ValueError("Cosmic input contains Inf.")

        return True

    @classmethod
    def validate_inputs(
        cls,
        tensor,
        prior,
        station_id,
        cosmic_input,
    ):
        cls.validate_tensor(tensor)
        cls.validate_prior(prior)
        cls.validate_station_id(station_id)
        cls.validate_cosmic(cosmic_input)

        return True
