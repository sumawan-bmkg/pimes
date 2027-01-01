import argparse

from inference import run_inference
from batch_runner import run_batch
from result_writer import save_results


def parse_args():

    parser = argparse.ArgumentParser(
        description="PIMES Runtime"
    )
    parser.add_argument(
        "--output",
        default="runtime_results.json",
    )


    parser.add_argument(
        "--checkpoint",
        required=True,
    )

    parser.add_argument(
        "--year",
        type=int,
        required=True,
    )

    parser.add_argument(
        "--month",
        type=int,
        required=True,
    )

    parser.add_argument(
        "--day",
        type=int,
        required=True,
    )

    parser.add_argument(
        "--station",
        default=None,
    )

    parser.add_argument(
        "--batch",
        action="store_true",
        help="Run all stations",
    )

    parser.add_argument(
        "--data-root",
        required=True,
    )

    parser.add_argument(
        "--kp",
        type=float,
        default=0.0,
    )

    parser.add_argument(
        "--dst",
        type=float,
        default=0.0,
    )

    return parser.parse_args()


def main():

    args = parse_args()

    print("=" * 70)
    print("PIMES RUNTIME")
    print("=" * 70)

    if args.batch:

        print()
        print("Running batch inference...")
        print()

        results = run_batch(
            checkpoint_path=args.checkpoint,
            year=args.year,
            month=args.month,
            day=args.day,
            data_root=args.data_root,
            kp_norm=args.kp,
            dst_norm=args.dst,
        )

        outfile = save_results(
            results=results,
            output_path=args.output,
            model_name=args.checkpoint.split("/")[-1],
            run_date=f"{args.year:04d}-{args.month:02d}-{args.day:02d}",
        )

        print()
        print("Batch finished")
        print(outfile)

        return

    if args.station is None:
        raise RuntimeError(
            "Specify --station or use --batch"
        )

    result = run_inference(
        checkpoint_path=args.checkpoint,
        year=args.year,
        month=args.month,
        day=args.day,
        station_code=args.station,
        data_root=args.data_root,
        kp_norm=args.kp,
        dst_norm=args.dst,
    )

    print()
    print("Inference Result")
    print("-" * 40)

    for k, v in result.items():
        print(f"{k:20s}: {v}")


if __name__ == "__main__":
    main()

