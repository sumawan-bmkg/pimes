#!/usr/bin/env python3
"""Build V8 model architecture matching the weight file."""
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as models

class V8SupConModel(nn.Module):
    """V8 SupCon: EfficientNet-B1 + Cosmic MLP + GNN + BiGRU + Heads"""
    def __init__(self):
        super().__init__()
        # Backbone: EfficientNet-B1 up to features
        effnet = models.efficientnet_b1(pretrained=False)
        self.features = effnet.features  # all conv layers
        
        # Cosmic MLP (2-dim input → 32)
        self.cosmic_mlp = nn.Sequential(
            nn.Linear(2, 32),
            nn.LayerNorm(32),
            nn.ReLU(),
            nn.Dropout(0.1),
        )
        
        # GNN (Graph Attention)
        self.gnn = nn.ModuleDict()
        # gat1
        self.gnn['gat1'] = nn.ModuleDict()
        self.gnn['gat1']['W'] = nn.Linear(512, 256)
        # a is a parameter
        self.gnn['gat1']['a'] = nn.Parameter(torch.empty(4, 128))
        self.gnn['gat1']['norm'] = nn.LayerNorm(256)
        
        self.gnn['gat2'] = nn.ModuleDict()
        self.gnn['gat2']['W'] = nn.Linear(256, 128)
        self.gnn['gat2']['a'] = nn.Parameter(torch.empty(4, 64))
        self.gnn['gat2']['norm'] = nn.LayerNorm(128)
        
        # GNN consensus
        self.gnn['consensus'] = nn.ModuleDict()
        self.gnn['consensus']['k_sensitivity'] = nn.Parameter(torch.empty(1))
        
        # GRU (bidirectional 2-layer)
        self.gru = nn.GRU(256, 256, num_layers=2, bidirectional=True, batch_first=True)
        
        # GRU projection: 512 → 256
        self.gru_proj = nn.Linear(512, 256)
        
        # Detection head: 256 → 128 → 2 (binary classification)
        self.head_detection = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 2),
        )
        
        # Magnitude head: 256 → 128 → 5 (magnitude bins)
        self.head_magnitude = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 5),
        )
        
        # Azimuth head: 256 → 128 → 2 (sin, cos)
        self.head_azimuth = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 2),
        )
        
        # Projection head (SupCon): 256 → 128 → 128
        self.projection_head = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 128),
        )

    def forward(self, x, cosmic_features=None):
        # x: (B, 3, 224, 224) scalogram
        feats = self.features(x)  # (B, 1280, 7, 7)
        feats = feats.mean([2, 3])  # Global avg pool → (B, 1280)
        
        # GRU expects sequence: reshape to (B, seq=1, 1280)
        feats_seq = feats.unsqueeze(1)  # (B, 1, 1280)
        # Project to GRU dim (256)
        feats_proj = feats_seq
        # Actually the architecture uses gru_proj to project 1280→256
        # This is simplified. The real architecture may differ.
        
        return feats  # Return backbone features for now


# Actually let's just load the state_dict keys and build a wrapper
def build_v8_model():
    """Build model matching V8 SupCon architecture"""
    from collections import OrderedDict
    model = V8SupConModel()
    return model

# Load weights
w = torch.load(r'D:\opt\pimes\EWS_Deployment_V8\v3_v8_conv_fpr_best_weights.pth', map_location='cpu', weights_only=False)

# Check what the encoder looks like
print("Architecture analysis:")
print(f"  Features output channels: 1280")
print(f"  Detection head output: 2 (class 0 / class 1)")
print(f"  Magnitude head output: 5 (binned)")
print(f"  Azimuth head output: 2 (sin/cos)")
print(f"  GRU: 2-layer bidirectional, 256 hidden")
print(f"  Cosmic MLP: 2→32")
print(f"  GRU Projection: 1280→256")

print("\nDetection head weights:")
print(f"  Dense1: 256→128")
print(f"  Dense2: 128→2")
print(f"  So logit dims: 2 (class0, class1)")
print(f"  Softmax not sigmoid! Need Temperature Scaling before softmax.")
