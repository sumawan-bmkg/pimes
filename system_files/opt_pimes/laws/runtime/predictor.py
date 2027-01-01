from pathlib import Path
import sys

ROOT = Path("/opt/pimes")

sys.path.insert(0, str(ROOT / "laws"))

from app.utils.prior_loader import get_prior_for_station
from load_model import load_model


class RuntimePredictor:

    def __init__(
        self,
        checkpoint_path,
        device="cpu",
    ):

        self.model = load_model(
            checkpoint_path=checkpoint_path,
            device=device,
        )

        self.device = device
        self.station_cache = {}

    def prepare_station_inputs(
        self,
        station_code,
    ):
        """
        Returns
        -------
        station_id : torch.Tensor (1,)
        prior_vec : torch.Tensor (1,360)
        """

        import torch

        sid, prior = get_prior_for_station(
            station_code,
            device=self.device,
        )

        station_id = torch.tensor(
            [sid],
            dtype=torch.long,
        )

        prior_vec = prior.unsqueeze(0).float()

        return station_id, prior_vec

    def predict(
        self,
        tensor,
        x_cosmic,
        station_id,
        prior_vec,
    ):

        import torch

        if tensor.ndim != 3:
            raise RuntimeError(
                f"Expected (3,128,1440), got {tensor.shape}"
            )

        x_img = torch.from_numpy(tensor)
        x_img = x_img.unsqueeze(0)
        x_img = x_img.float()

        return self.model.predict(
            x_img,
            x_cosmic,
            station_id,
            prior_vec,
        )

    def predict_station(
        self,
        tensor,
        station_code,
        x_cosmic,
    ):
        """
        Convenience wrapper using station code.
        """

        station_id, prior_vec = self.prepare_station_inputs(
            station_code
        )

        return self.predict(
            tensor,
            x_cosmic,
            station_id,
            prior_vec,
        )

