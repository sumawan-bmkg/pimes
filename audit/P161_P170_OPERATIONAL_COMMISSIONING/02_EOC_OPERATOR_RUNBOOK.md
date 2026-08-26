# PIMES V9.5-R EOC OPERATOR STANDARD OPERATING PROCEDURE (SOP)
================================================================================
1. DAILY MONITORING:
   - Verify 24/24 canonical stations are active on the EOC Dashboard.
   - Check Space Weather index (Kp < 5.0, Dst > -50 nT).
   - Ensure hourly inference cycle latency stays < 60 seconds (Budget: 3600s).

2. ALERT VALIDATION & MULTI-SIG PROCEDURE:
   - When Model Risk Probability P >= tau_regime (e.g. 0.3800 in Regime A):
     a. Duty Seismologist reviews tectonic hypocenter & epicentral distance.
     b. Duty Geomagnetist reviews ULF PC3 power & Z/H polarization ratio.
     c. Both sign the candidate alert using their hardware cryptographic tokens.
     d. Head of EOC / Director reviews the dual signatures and executes Master Release.
   - Alert is automatically dispatched over private LAN to BNPB Pusdalops (< 45s).

3. EMERGENCY SHUTDOWN & KILL-SWITCH:
   - In case of abnormal alert storm or system divergence:
     Execute: `sudo /opt/pimes/scripts/emergency_killswitch.sh`
     System guarantees complete process isolation and socket purge in < 35 ms.
