"""Supabase Persistence & CheckpointStore adapter (Tasks D05)."""

from app.persistence.supabase_repo import (
    SupabaseCheckpointStore,
    SupabasePersistenceError,
    SupabaseRepository,
    build_signal_id,
    compute_evidence_hash,
    create_checkpoint_store,
)

__all__ = [
    "SupabaseCheckpointStore",
    "SupabasePersistenceError",
    "SupabaseRepository",
    "build_signal_id",
    "compute_evidence_hash",
    "create_checkpoint_store",
]
