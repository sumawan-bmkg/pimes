# ALERT POLICY STATE MACHINE
================================================================================
State Machine Operasional PIMES V9.5-R:
- STATE 0: NORMAL (P <= 0.3714, D_ACTIVE <= 250 km)
- STATE 1: DATA_DEGRADED (Data hilang > 5%, Sensor Health Warning)
- STATE 2: MODEL_SIGNAL (P > 0.3714, Belum terverifikasi fisika)
- STATE 3: OBSERVABLE_RISK_CANDIDATE (P > 0.3714 & ULF Exceedance terkonfirmasi)
- STATE 4: INTERNAL_DUTY_WARNING (Terkirim ke meja tugas EOC BMKG)
- STATE 5: HUMAN_MULTI_SIG_REVIEW (Review oleh 3 reviewer berwenang)
- STATE 6: CONTROLLED_PILOT_ELIGIBLE (Otorisasi parsial untuk uji coba internal)
- STATE 7: PUBLIC_RELEASE (Status: HARD_DISABLED pada V1.0_RC1)
- STATE 8: FAIL_CLOSED (Default fallback untuk semua kondisi error/anomali data)
