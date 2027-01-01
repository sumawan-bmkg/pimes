"""
ScientificVersion — three-axis versioning for scientific artifacts.

Every artifact carries schema_version, scientific_version, software_version.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScientificVersion:
    """Three-axis versioning.

    - schema_version:  data structure version (bumps when fields change)
    - scientific_version: algorithm/formula version (bumps when physics changes)
    - software_version:  code release (bumps with deployment)
    """
    schema_version: int = 1
    scientific_version: str = "1.0"
    software_version: str = ""


@dataclass(frozen=True)
class ArtifactLineage:
    """Track origin of an artifact through the pipeline.

    Full chain: Raw → Validated → Signal → Tensor → Prediction → Evidence → Fusion → Alert.
    """
    artifact_uuid: str = ""
    source_uuid: str = ""            # UUID of input artifact
    batch_uuid: str = ""
    station_code: str = ""
    creator_stage: str = ""          # "TensorStage"
    consumer_stage: str = ""         # "InferenceStage"
    model_version: str = ""
    checkpoint_hash: str = ""
    processor_chain: tuple[str, ...] = ()
    version: ScientificVersion = ...
    created_at: str = ""

    def __post_init__(self):
        if self.version is ...:
            object.__setattr__(self, 'version', ScientificVersion())


@dataclass(frozen=True)
class ArtifactInfo:
    """Metadata about a pipeline artifact type.

    Registered in ArtifactRegistry.  Used by scheduler, cache, persistence.
    """
    name: str                        # "TensorData"
    artifact_type: type              # TensorData class
    description: str = ""
    tags: tuple[str, ...] = ()       # "input", "intermediate", "output", "metadata"

    # Lifecycle
    creator_stage: str = ""          # "TensorStage"
    consumer_stage: str = ""         # "InferenceStage"
    schema_version: int = 1
    immutable: bool = True
    persistable: bool = False
    cacheable: bool = True
    deterministic: bool = True


@dataclass
class ArtifactRegistry:
    """Registry of all pipeline artifact types.

    Allows scheduler, cache, and persistence to operate generically
    without knowing concrete types.
    """
    _artifacts: dict[str, ArtifactInfo] = ...

    def __post_init__(self):
        if self._artifacts is ...:
            object.__setattr__(self, '_artifacts', {})

    def register(self, info: ArtifactInfo) -> None:
        self._artifacts[info.name] = info

    def get(self, name: str) -> ArtifactInfo | None:
        return self._artifacts.get(name)

    def list(self, tag: str = "") -> list[ArtifactInfo]:
        if tag:
            return [a for a in self._artifacts.values() if tag in a.tags]
        return list(self._artifacts.values())

    def persistable(self) -> list[ArtifactInfo]:
        return [a for a in self._artifacts.values() if a.persistable]

    def cacheable(self) -> list[ArtifactInfo]:
        return [a for a in self._artifacts.values() if a.cacheable]

    @property
    def count(self) -> int:
        return len(self._artifacts)
