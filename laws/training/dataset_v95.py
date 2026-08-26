"""
V9.5 HDF5 Dataset — with label support and unsupervised fallback.
===============================================================
Reads daily scalogram H5 files, extracts labels from catalog CSV or H5.
"""

import os, re, glob, json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path

import h5py
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader, WeightedRandomSampler

from config_v95 import TrainingConfig


# Station name → station index (0-22) — MUST match model embedding table
_STATIONS = [
    'ALR', 'AMB', 'CLP', 'GTO', 'KPY', 'LPS', 'LUT', 'LWA', 'LWK',
    'MLB', 'PLU', 'ROT', 'SBG', 'SCN', 'SKB', 'SMI', 'SRG', 'SRO',
    'TNT', 'TRD', 'TRT', 'YOG',
    # some old files use MTH as station code
]
_STATION_TO_IDX = {s: i for i, s in enumerate(_STATIONS)}


def _station_to_idx(station: str) -> int:
    try:
        return _STATION_TO_IDX[station]
    except KeyError:
        return 0  # fallback to ALR index


def _parse_date_from_filename(filename: str) -> Optional[str]:
    """Extract YYYY-MM-DD from scalogram_STATION_YYYYMMDD.h5."""
    m = re.search(r'(\d{4})(\d{2})(\d{2})', filename)
    if m:
        return f'{m.group(1)}-{m.group(2)}-{m.group(3)}'
    return None


def _load_labels_csv(csv_path: str) -> Dict[str, dict]:
    """Load labels catalog CSV. Returns {filename: {event, mag, azm, ...}}."""
    import csv
    labels = {}
    if not os.path.exists(csv_path):
        return labels
    with open(csv_path) as f:
        reader = csv.DictReader(f)
        for row in reader:
            fn = os.path.basename(row['filename'])
            labels[fn] = {
                'event': int(row.get('event', 0)),
                'mag': float(row.get('magnitude', -1)),
                'azm': float(row.get('azimuth', 0.0)),
                'gate': float(row.get('gate', 0.0)),
                'distance_km': float(row.get('distance_km', 9999)),
            }
    return labels


class ScalogramDataset(Dataset):
    """
    V9.5 Dataset for scalogram HDF5 files.

    Supports:
    - Labeled samples: extracted from H5 'label_*' datasets or catalog CSV
    - Unlabeled samples: consistency/contrastive loss only
    - Station-balanced sampling
    """

    def __init__(
        self,
        config: TrainingConfig,
        split: str = 'train',    # 'train', 'val', 'test'
        labeled_only: bool = False,
        transform: bool = True,
        exclude_stations: tuple = (),
    ):
        self.config = config
        self.split = split
        self.transform = transform if split == 'train' else False
        self.labeled_only = labeled_only
        self.exclude_stations = set(exclude_stations)

        # Discover H5 files
        self.files = sorted(glob.glob(os.path.join(config.data_root, 'scalogram_*.h5')))
        all_fns = [os.path.basename(f) for f in self.files]
        print(f'[Dataset] Found {len(self.files)} H5 files in {config.data_root}')

        # Load labels
        self.csv_labels = _load_labels_csv(config.labels_path) if os.path.exists(config.labels_path) else {}
        if self.csv_labels:
            print(f'[Dataset] Loaded {len(self.csv_labels)} labels from CSV')
        else:
            print(f'[Dataset] WARNING: No labels CSV found at {config.labels_path}')

        # Build index: list of (filepath, station, is_labeled, label_dict)
        self.samples = []  # list of (filepath, station, station_id, is_labeled, label_dict)
        labeled_files = set()

        for fp in self.files:
            fn = os.path.basename(fp)
            stn = fn.split('_')[1] if '_' in fn else 'ALR'
            if stn in self.exclude_stations:
                continue
            sid = _station_to_idx(stn)

            # Check H5 for labels
            h5_label = None
            if config.use_h5_labels:
                try:
                    with h5py.File(fp, 'r') as f:
                        d = f['daily']
                        if stn in d:
                            g = d[stn]
                            if 'label_event' in g and 'label_mag' in g:
                                ev = int(np.array(g['label_event']).flat[0])
                                if ev >= 0:  # valid label
                                    h5_label = {
                                        'event': ev,
                                        'mag': int(np.array(g['label_mag']).flat[0]),
                                        'azm': float(np.array(g['label_azm']).flat[0]) if 'label_azm' in g else 0.0,
                                    }
                                    labeled_files.add(fn)
                except Exception:
                    pass

            # Check CSV for labels
            csv_label = self.csv_labels.get(fn)
            label = h5_label or csv_label

            is_labeled = label is not None

            # Split
            if split == 'test' and is_labeled:
                # Only include labeled in test
                self.samples.append((fp, stn, sid, is_labeled, label))
            elif split in ('train', 'val'):
                # For train/val, if labeled_only, skip unlabeled
                if labeled_only and not is_labeled:
                    continue
                # Split by date or random
                self.samples.append((fp, stn, sid, is_labeled, label))

        # If no labels from catalog, use random 85/15 split
        if len(self.csv_labels) == 0:
            rng = np.random.RandomState(config.random_seed)
            n = len(self.samples)
            idxs = list(range(n))
            rng.shuffle(idxs)
            if split == 'train':
                self.samples = [self.samples[i] for i in idxs[:int(n * (1 - config.val_ratio - config.test_ratio))]]
            elif split == 'val':
                val_end = int(n * (1 - config.test_ratio))
                val_start = int(n * (1 - config.val_ratio - config.test_ratio))
                self.samples = [self.samples[i] for i in idxs[val_start:val_end]]
            else:
                self.samples = [self.samples[i] for i in idxs[int(n * (1 - config.test_ratio)):]]

        self._cache = {}
        self._n_labeled = sum(1 for _, _, _, lbl, _ in self.samples if lbl)
        self._n_unlabeled = len(self.samples) - self._n_labeled

        print(f'[Dataset] Split={split}: {len(self.samples)} samples ({self._n_labeled} labeled, {self._n_unlabeled} unlabeled)')

    def __len__(self) -> int:
        return len(self.samples)

    def _load_tensor(self, path: str, station: str) -> Tuple[np.ndarray, np.ndarray]:
        """Load scalogram tensor + cosmic features from H5. Returns (img, cosmic)."""
        if path in self._cache:
            img, cosmic = self._cache[path]
            return img.copy(), cosmic.copy()

        with h5py.File(path, 'r') as f:
            d = f['daily']
            g = d[station]
            img = np.array(g['tensors'], dtype=np.float32)   # (1, 3, 128, 1440)
            cosmic = np.array(g['cosmic_features'], dtype=np.float32)  # (1, 2)
            # Squeeze batch dim
            if img.shape[0] == 1:
                img = img[0]
            if cosmic.shape[0] == 1:
                cosmic = cosmic[0]

        if self.config.cache_tensors:
            self._cache[path] = (img.copy(), cosmic.copy())

        return img, cosmic

    def _augment(self, img: np.ndarray, cosmic: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Apply augmentation: time shift, amplitude scaling, noise."""
        if not self.transform:
            return img, cosmic

        rng = np.random.RandomState()
        # Time shift (roll along last dim)
        shift = rng.randint(-self.config.time_shift_max, self.config.time_shift_max + 1)
        if shift != 0:
            img = np.roll(img, shift, axis=-1)

        # Amplitude scaling per channel
        for c in range(img.shape[0]):
            scale = rng.uniform(*self.config.amp_scale_range)
            img[c] *= scale

        # Gaussian noise
        noise = rng.randn(*img.shape).astype(np.float32) * self.config.noise_std
        img += noise

        return img, cosmic

    def _load_prior(self, station: str) -> np.ndarray:
        """Load 360-dim prior vector for station."""
        prior_path = os.path.join(self.config.priors_root, f'prior_{station}.pt')
        if not os.path.exists(prior_path):
            # Try priors/priors/
            prior_path = os.path.join(self.config.priors_root, 'priors', f'prior_{station}.pt')
        if not os.path.exists(prior_path):
            return np.ones(360, dtype=np.float32) / 360.0  # uniform fallback
        try:
            prior = torch.load(str(prior_path), map_location='cpu', weights_only=True)
            if isinstance(prior, torch.Tensor):
                return prior.numpy().astype(np.float32).flatten()
            return np.asarray(prior, dtype=np.float32).flatten()
        except Exception:
            return np.ones(360, dtype=np.float32) / 360.0

    def __getitem__(self, idx: int) -> dict:
        fp, stn, sid, is_labeled, label = self.samples[idx]

        img, cosmic = self._load_tensor(fp, stn)
        img, cosmic = self._augment(img, cosmic)

        prior = self._load_prior(stn)

        # Convert to tensors
        img_t = torch.from_numpy(img)                    # (3, 128, 1440)
        cosmic_t = torch.from_numpy(cosmic)              # (2,)
        prior_t = torch.from_numpy(prior)                # (360,)
        stn_t = torch.tensor(sid, dtype=torch.long)      # scalar

        sample = {
            'x_img': img_t,
            'x_cosmic': cosmic_t,
            'prior_vec': prior_t,
            'station_id': stn_t,
            'filename': os.path.basename(fp),
            'is_labeled': is_labeled,
        }

        if is_labeled and label is not None:
            sample['y_event'] = torch.tensor(label['event'], dtype=torch.long)
            # Magnitude: 5-class (0-4), -1 means unknown
            if label['mag'] >= 0:
                sample['y_mag'] = torch.tensor(int(label['mag']), dtype=torch.long)
            else:
                sample['y_mag'] = torch.tensor(0, dtype=torch.long)
            # Azimuth: sin/cos representation
            azm = label.get('azm', 0.0)
            azm_rad = np.radians(azm)
            sample['y_azm'] = torch.tensor([np.sin(azm_rad), np.cos(azm_rad)], dtype=torch.float32)
            # Gate: 0-1 confidence
            sample['y_gate'] = torch.tensor(label.get('gate', 1.0), dtype=torch.float32)
        else:
            # Dummy targets for unlabeled (ignored in loss)
            sample['y_event'] = torch.tensor(0, dtype=torch.long)
            sample['y_mag'] = torch.tensor(0, dtype=torch.long)
            sample['y_azm'] = torch.tensor([0.0, 1.0], dtype=torch.float32)
            sample['y_gate'] = torch.tensor(0.0, dtype=torch.float32)

        return sample


def create_balanced_sampler(labels, target_ratio: float = 0.33, num_samples: int = None):
    """
    WeightedRandomSampler with inverse class-frequency weights.

    Weights: w_neg = 1/n_neg, w_pos = ((1-r)/r) * 1/n_pos
    With r = target_ratio (minority fraction per batch):
      r = 0.5 -> perfectly balanced 1:1
      r = 0.33 -> ~33% minority (negative) per batch

    Unlabeled samples (label == -1) get weight 0 -> never sampled.

    Args:
        labels: list/array of binary labels (0/1) or -1 for unlabeled
        target_ratio: target minority (negative) fraction per batch
        num_samples: number of samples to draw; default len(labels)

    Returns:
        torch.utils.data.WeightedRandomSampler
    """
    labels = np.asarray(labels)
    valid = labels >= 0
    n_neg = int((labels[valid] == 0).sum())
    n_pos = int((labels[valid] == 1).sum())

    if n_neg == 0 or n_pos == 0:
        raise ValueError(f'Balanced sampler needs both classes; got neg={n_neg} pos={n_pos}')

    weights = np.zeros(len(labels), dtype=np.float64)
    w_neg = 1.0 / n_neg
    w_pos = ((1.0 - target_ratio) / max(target_ratio, 1e-6)) * (1.0 / n_pos)
    weights[labels == 0] = w_neg
    weights[labels == 1] = w_pos

    num = num_samples or len(labels)
    return torch.utils.data.WeightedRandomSampler(
        torch.from_numpy(weights), num_samples=num, replacement=True
    )


def verify_batch_distribution(dataloader, num_batches: int = 5):
    """
    Iterate a few batches and log positive/negative sample counts.
    Confirms sampler actually balances mini-batches.
    """
    print(f'[SamplerCheck] Verifying {num_batches} batches...')
    total_pos, total_neg, n_batches = 0, 0, 0
    for i, batch in enumerate(dataloader):
        if i >= num_batches:
            break
        y = batch['y_event'].numpy()
        pos = int((y == 1).sum())
        neg = int((y == 0).sum())
        total_pos += pos
        total_neg += neg
        n_batches += 1
        frac_neg = neg / (pos + neg + 1e-8)
        print(f'  batch {i}: pos={pos} neg={neg} neg_frac={frac_neg:.2f}')
    if n_batches:
        print(f'[SamplerCheck] Overall: pos={total_pos} neg={total_neg} '
              f'neg_frac={total_neg / (total_pos + total_neg + 1e-8):.2f}')
    return total_pos, total_neg


def create_dataloaders(
    config: TrainingConfig,
) -> Tuple[DataLoader, DataLoader, Optional[DataLoader], Optional[DataLoader]]:
    """
    Create train/val/test/unlabeled dataloaders.

    Returns:
        train_loader, val_loader, test_loader, unlabeled_loader
    """
    train_ds = ScalogramDataset(config, split='train', labeled_only=False, transform=True, exclude_stations=getattr(config, 'exclude_stations', ()))
    val_ds = ScalogramDataset(config, split='val', labeled_only=True, transform=False, exclude_stations=getattr(config, 'exclude_stations', ()))
    test_ds = ScalogramDataset(config, split='test', labeled_only=True, transform=False, exclude_stations=getattr(config, 'exclude_stations', ())) if config.test_ratio > 0 else None

    # Balance sampler for labeled data in training
    labeled_idxs = [i for i, (_, _, _, lbl, _) in enumerate(train_ds.samples) if lbl]
    unlabeled_idxs = [i for i, (_, _, _, lbl, _) in enumerate(train_ds.samples) if not lbl]

    def _collate(batch):
        keys = batch[0].keys()
        out = {}
        for k in keys:
            if isinstance(batch[0][k], torch.Tensor):
                out[k] = torch.stack([b[k] for b in batch])
            elif isinstance(batch[0][k], str):
                out[k] = [b[k] for b in batch]
            else:
                out[k] = [b[k] for b in batch]
        return out

    use_balanced = getattr(config, 'use_balanced_sampler', False)
    if use_balanced:
        labels = []
        for _, _, _, is_lbl, lbl in train_ds.samples:
            if is_lbl and lbl is not None:
                labels.append(int(lbl['event']))
            else:
                labels.append(-1)
        sampler = create_balanced_sampler(
            labels,
            target_ratio=getattr(config, 'target_minority_ratio', 0.33),
        )
        train_loader = DataLoader(
            train_ds,
            batch_size=config.batch_size,
            sampler=sampler,          # sampler overrides shuffle
            num_workers=config.num_workers,
            collate_fn=_collate,
            pin_memory=True,
        )
    else:
        train_loader = DataLoader(
            train_ds,
            batch_size=config.batch_size,
            shuffle=True,
            num_workers=config.num_workers,
            collate_fn=_collate,
            pin_memory=True,
        )

    val_loader = DataLoader(
        val_ds,
        batch_size=config.batch_size,
        shuffle=False,
        num_workers=config.num_workers,
        collate_fn=_collate,
        pin_memory=True,
    )

    test_loader = DataLoader(
        test_ds,
        batch_size=config.batch_size,
        shuffle=False,
        num_workers=config.num_workers,
        collate_fn=_collate,
    ) if test_ds is not None else None

    # Dedicated unlabeled loader for consistency training
    if unlabeled_idxs and config.unsupervised_batch_ratio > 0 and not config.use_h5_labels:
        # Subset dataset with only unlabeled
        ul_ds = ScalogramDataset(config, split='train', labeled_only=False, transform=True)
        ul_ds = torch.utils.data.Subset(ul_ds, unlabeled_idxs)
        unlabeled_loader = DataLoader(
            ul_ds,
            batch_size=int(config.batch_size * config.unsupervised_batch_ratio),
            shuffle=True,
            num_workers=config.num_workers,
            collate_fn=_collate,
        )
    else:
        unlabeled_loader = None

    return train_loader, val_loader, test_loader, unlabeled_loader
