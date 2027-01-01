from station_iterator import load_station_list
from inference import run_inference


def get_all_stations():
    return load_station_list()


def run_batch(
    checkpoint_path,
    year,
    month,
    day,
    data_root,
    kp_norm=0.0,
    dst_norm=0.0,
):
    results = []

    stations = get_all_stations()

    for station in stations:

        try:
            result = run_inference(
                checkpoint_path=checkpoint_path,
                year=year,
                month=month,
                day=day,
                station_code=station,
                data_root=data_root,
                kp_norm=kp_norm,
                dst_norm=dst_norm,
            )

            results.append({
                "station": station,
                "status": "ok",
                "prediction": result,
            })

        except FileNotFoundError as e:

            print(f"[SKIP] {station}: {e}")

            results.append({
                "station": station,
                "status": "missing_data",
                "error": str(e),
            })

    return results
