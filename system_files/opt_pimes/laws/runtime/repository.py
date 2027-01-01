from psycopg2.extras import RealDictCursor
import psycopg2

import service_config as cfg


class RuntimeRepository:
    """
    PostgreSQL repository for PIMES Runtime.
    """

    def _connect(self):
        return psycopg2.connect(
            host=cfg.DB_HOST,
            port=cfg.DB_PORT,
            database=cfg.DB_NAME,
            user=cfg.DB_USER,
            password=cfg.DB_PASSWORD,
        )

    def get_latest_batch(self):
        conn = self._connect()

        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:

                cur.execute(
                    """
                    SELECT *
                    FROM runtime_batches
                    ORDER BY id DESC
                    LIMIT 1
                    """
                )

                return cur.fetchone()

        finally:
            conn.close()

    def get_batch(self, batch_id):
        conn = self._connect()

        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:

                cur.execute(
                    """
                    SELECT *
                    FROM runtime_batches
                    WHERE id=%s
                    """,
                    (batch_id,),
                )

                return cur.fetchone()

        finally:
            conn.close()

    def get_batches(self, limit=20):
        conn = self._connect()

        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:

                cur.execute(
                    """
                    SELECT *
                    FROM runtime_batches
                    ORDER BY id DESC
                    LIMIT %s
                    """,
                    (limit,),
                )

                return cur.fetchall()

        finally:
            conn.close()

    def get_latest_results(self):
        batch = self.get_latest_batch()

        if batch is None:
            return []

        conn = self._connect()

        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:

                cur.execute(
                    """
                    SELECT *
                    FROM runtime_predictions
                    WHERE batch_id=%s
                    ORDER BY station
                    """,
                    (batch["id"],),
                )

                return cur.fetchall()

        finally:
            conn.close()

    def get_station_prediction(self, station):
        batch = self.get_latest_batch()

        if batch is None:
            return None

        conn = self._connect()

        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:

                cur.execute(
                    """
                    SELECT *
                    FROM runtime_predictions
                    WHERE batch_id=%s
                    AND station=%s
                    LIMIT 1
                    """,
                    (
                        batch["id"],
                        station.upper(),
                    ),
                )

                return cur.fetchone()

        finally:
            conn.close()

    def get_statistics(self):
        conn = self._connect()

        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:



                cur.execute(
                    """
                    SELECT
                        COUNT(*) AS total_batches,
                        SUM(total) AS processed,
                        SUM(success) AS success,
                        SUM(missing) AS missing,
                        SUM(failed) AS failed
                    FROM runtime_batches
                    """
                )

                return cur.fetchone()

        finally:
            conn.close()

