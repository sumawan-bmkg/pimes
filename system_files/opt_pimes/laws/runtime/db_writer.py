import json

import psycopg2
from psycopg2.extras import Json

import service_config as cfg


class DBWriter:
    """
    PostgreSQL writer for runtime payload.
    """

    def __init__(self):
        pass

    def write_payload(self, payload):

        conn = psycopg2.connect(
            host=cfg.DB_HOST,
            port=cfg.DB_PORT,
            database=cfg.DB_NAME,
            user=cfg.DB_USER,
            password=cfg.DB_PASSWORD,
        )

        try:

            cur = conn.cursor()

            runtime = payload["runtime"]

            cur.execute(
                """
                INSERT INTO runtime_batches
                (
                    run_time,
                    model,
                    total,
                    success,
                    missing,
                    failed
                )
                VALUES (%s,%s,%s,%s,%s,%s)
                RETURNING id
                """,
                (
                    runtime["date"],
                    runtime["model"],
                    runtime["total"],
                    runtime["success"],
                    runtime["missing"],
                    runtime["failed"],
                ),
            )

            batch_id = cur.fetchone()[0]

            for row in payload["results"]:

                prediction = row.get("prediction")


                cur.execute(
                    """
                    INSERT INTO runtime_predictions
                    (
                        batch_id,
                        station,
                        status,
                        detection_prob,
                        detection_class,
                        azimuth_deg,
                        azimuth_sin,
                        azimuth_cos,
                        gate_value,
                        prediction,
                        error
                    )
                    VALUES
                    (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        batch_id,
                        row["station"],
                        row["status"],
                        prediction.get("detection_prob") if prediction else None,
                        prediction.get("detection_class") if prediction else None,
                        prediction.get("azimuth_deg") if prediction else None,
                        prediction.get("azimuth_sin") if prediction else None,
                        prediction.get("azimuth_cos") if prediction else None,
                        prediction.get("gate_value") if prediction else None,
                        Json(prediction) if prediction else None,
                        row.get("error"),
                    ),
                )

            conn.commit()

            return batch_id

        finally:
            conn.close()

