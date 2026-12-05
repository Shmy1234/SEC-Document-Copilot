"""Launch a supervised fine-tuning job for the router.

    uv run python -m finetune.train_router [--base-model gpt-4.1-nano-2025-04-14] [--dry-run]

Writes train/validation JSONL to finetune/out/, uploads both, starts the job
and waits for it. The printed model id goes into OPENAI_ROUTER_MODEL, then
`python -m finetune.eval_router` compares it with the prompted baseline.
"""

import argparse
import time
from pathlib import Path

from finetune.router_dataset import load_labels, split, write_jsonl

OUT = Path(__file__).with_name("out")
TERMINAL = {"succeeded", "failed", "cancelled"}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-model", default="gpt-4.1-nano-2025-04-14")
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--dry-run", action="store_true", help="Only write the JSONL files.")
    args = parser.parse_args()

    train, validation = split(load_labels())
    train_path = write_jsonl(train, OUT / "router_train.jsonl")
    validation_path = write_jsonl(validation, OUT / "router_validation.jsonl")
    print(f"train={len(train)} validation={len(validation)} -> {OUT}")
    if args.dry_run:
        return

    from openai import OpenAI

    from app.config import settings

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    files = {
        name: client.files.create(file=path.open("rb"), purpose="fine-tune").id
        for name, path in (("train", train_path), ("validation", validation_path))
    }
    job = client.fine_tuning.jobs.create(
        model=args.base_model,
        training_file=files["train"],
        validation_file=files["validation"],
        suffix="dc-router",
        seed=7,
        hyperparameters={"n_epochs": args.epochs},
    )
    print(f"job {job.id} started on {args.base_model}")
    while job.status not in TERMINAL:
        time.sleep(30)
        job = client.fine_tuning.jobs.retrieve(job.id)
        print(f"  {job.status}")
    if job.status != "succeeded":
        raise SystemExit(f"fine-tuning {job.status}: {job.error}")
    print(f"\nOPENAI_ROUTER_MODEL=openai:{job.fine_tuned_model}")


if __name__ == "__main__":
    main()
