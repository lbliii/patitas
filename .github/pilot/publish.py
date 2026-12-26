"""Produce an immutable, signed directory for the Patitas tag pilot."""

import base64
import datetime as dt
import hashlib
import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from furatena.catalog.federation_artifacts import (
    hub_payload_digest,
    validate_federation_hub_manifest,
)
from furatena.catalog.federation_publish import (
    PublishShardOptions,
    StoredObject,
    build_published_shard,
    publish_shard,
)

ORIGIN = os.environ["PILOT_ORIGIN"]
IDENTITY = os.environ["PILOT_IDENTITY"]
REPO = "https://github.com/lbliii/patitas.git"
SOURCE = "53066cb2f1ec1aa0de40a46b208ba910d9bb7aeb"
PREDICATE = "https://github.com/lbliii/furatena/attestations/federation-pilot/v1"
ISSUER = "https://github.com/lbliii/patitas"
DEST = Path("public")
FROZEN = Path("frozen/mounts/patitas/0.7.3")
KEY = Ed25519PrivateKey.generate()
PUB = KEY.public_key().public_bytes_raw().hex()
EXPIRES = int(dt.datetime.now(dt.UTC).timestamp()) + 30 * 86400


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return base64.b64encode(data).decode()


def sign(name, subject):
    payload = canonical(
        {
            "_type": "https://in-toto.io/Statement/v1",
            "subject": [{"name": name, "digest": {"sha256": subject}}],
            "predicateType": PREDICATE,
            "predicate": {
                "source": REPO,
                "commit": SOURCE,
                "workflow": IDENTITY,
                "expires": EXPIRES,
            },
        }
    )
    kind = "application/vnd.in-toto+json"
    pae = f"DSSEv1 {len(kind)} {kind} {len(payload)} ".encode() + payload
    signed = canonical(
        {
            "payloadType": kind,
            "payload": encode(payload),
            "signatures": [{"keyid": PUB, "sig": encode(KEY.sign(pae))}],
        }
    )
    (DEST / f"{name}.dsse.json").write_bytes(signed)
    return {
        "kind": "dsse",
        "issuer": ISSUER,
        "identity": IDENTITY,
        "subject_sha256": subject,
        "url": f"{ORIGIN}/{name}.dsse.json",
        "sha256": digest(signed),
    }


class Directory:
    def inspect(self, key):
        file = DEST / key
        return StoredObject(file.stat().st_size) if file.exists() else None

    def put(self, key, source, *, create_only, **kwargs):
        assert create_only
        file = DEST / key
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("xb") as out, source.open("rb") as inp:
            shutil.copyfileobj(inp, out)

    def open(self, key):
        return (DEST / key).open("rb")


def options(temp, record):
    return PublishShardOptions(
        FROZEN,
        Path(temp),
        ORIGIN,
        {
            "signatures": [record],
            "attestations": [
                {"predicate_type": PREDICATE, "url": record["url"], "sha256": record["sha256"]}
            ],
        },
        repository_url=REPO,
        lifecycle_status="current",
        retention_days=30,
        pinned_by=("hub:patitas-pilot",),
    )


def main():
    DEST.mkdir()
    source = json.loads((FROZEN / "fingerprint.json").read_text())["source"]
    if source["resolved_ref"] != SOURCE or source["ref"] != "v0.7.3" or source["repo"] != REPO:
        raise ValueError("Unexpected source")
    # Compute the subject in private staging. Only the final, signed metadata is published.
    with TemporaryDirectory() as temp:
        draft = {
            "kind": "dsse",
            "issuer": ISSUER,
            "identity": IDENTITY,
            "url": ORIGIN + "/shard.dsse.json",
            "sha256": "0" * 64,
        }
        _, manifest = build_published_shard(options(temp, draft))
    record = sign("shard", manifest["fingerprint"])
    with TemporaryDirectory() as temp:
        result = publish_shard(options(temp, record), Directory())
    with TemporaryDirectory() as temp:
        replay = publish_shard(options(temp, record), Directory())
    if (
        replay.status != "up_to_date"
        or replay.uploaded_objects
        or replay.fingerprint != result.fingerprint
    ):
        raise RuntimeError("Replay must reuse all objects")
    key = result.manifest["identity"]["key"]
    hub = {
        "schema_version": 1,
        "manifest_type": "furatena-federation-hub",
        "generated_at": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "contracts": {
            "artifact": 1,
            "dcp_reader_min": 2,
            "dcp_reader_max": 3,
            "content_ir_reader_min": 3,
            "content_ir_reader_max": 3,
        },
        "shards": {key: result.hub_entry},
        "channels": {"patitas": {"latest": key, "stable": key, "editions": [key]}},
        "discovery": {
            "channels_field": "remote_federation",
            "hub_manifest_url": ORIGIN + "/hub.json",
            "refresh_after_seconds": 300,
            "max_manifest_bytes": 4194304,
            "max_shards": 10000,
            "failure_mode": "last-known-good-or-unavailable",
        },
    }
    subject = hub_payload_digest(hub)
    hub["integrity"] = {"algorithm": "sha256", "payload_sha256": subject}
    hub["signatures"] = [sign("hub", subject)]
    if errors := validate_federation_hub_manifest(hub):
        raise ValueError(errors)
    data = canonical(hub)
    (DEST / "hub.json").write_bytes(data)
    pin = {
        "origin": ORIGIN,
        "key": PUB,
        "identity": IDENTITY,
        "source": SOURCE,
        "expires": EXPIRES,
        "hub_sha256": digest(data),
        "fingerprint": result.fingerprint,
        "manifest_sha256": result.hub_entry["integrity"]["manifest_sha256"],
    }
    Path("pin.json").write_bytes(canonical(pin))
    print("PILOT PIN", canonical(pin).decode())
    print("Object count", result.uploaded_objects, "replayed", replay.reused_objects)


if __name__ == "__main__":
    main()
