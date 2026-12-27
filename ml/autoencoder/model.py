"""
WaterQualityAutoencoder: PyTorch Autoencoder for anomaly detection.

Architecture:
  Encoder: 6 → 16 → 8 → 3
  Decoder: 3 → 8 → 16 → 6
  Activation: ReLU
"""

try:
    import torch
    import torch.nn as nn

    class WaterQualityAutoencoder(nn.Module):
        """Autoencoder for water quality anomaly detection."""

        INPUT_DIM = 6
        LATENT_DIM = 3

        def __init__(self):
            super().__init__()
            self.encoder = nn.Sequential(
                nn.Linear(6, 16),
                nn.ReLU(),
                nn.Linear(16, 8),
                nn.ReLU(),
                nn.Linear(8, 3),
                nn.ReLU(),
            )
            self.decoder = nn.Sequential(
                nn.Linear(3, 8),
                nn.ReLU(),
                nn.Linear(8, 16),
                nn.ReLU(),
                nn.Linear(16, 6),
            )

        def forward(self, x):
            z = self.encoder(x)
            return self.decoder(z)

        def reconstruction_error(self, x):
            """MSE reconstruction error per sample."""
            with torch.no_grad():
                recon = self.forward(x)
                return ((x - recon) ** 2).mean(dim=1)

    TORCH_AVAILABLE = True

except ImportError:
    TORCH_AVAILABLE = False
    WaterQualityAutoencoder = None  # type: ignore
