# -*- coding: utf-8 -*-
"""
PIMES V9.5-R — Official Email Pure Renderer
"""
def render_email_html(ctx, all_events_summary):
    if not ctx.get('is_historical', True):
        badge_state = '<span style="background-color:#d32f2f;color:#ffffff;padding:4px 8px;border-radius:4px;font-weight:bold;">FORMAL WARNING</span>'
        subject_title = f"[PIMES V9.5-R] FORMAL WARNING | M{ctx['magnitude']:.2f} | {ctx['region'][:25]} | {ctx['bmkg_event_id']}"
    else:
        badge_state = '<span style="background-color:#546e7a;color:#ffffff;padding:4px 8px;border-radius:4px;font-weight:bold;">HISTORICAL RECONCILIATION</span>'
        subject_title = f"[PIMES V9.5-R] Historical Event Reconstruction | M{ctx['magnitude']:.2f} | {ctx['region'][:25]} | {ctx['bmkg_event_id']}"
        
    badge_gt = '<span style="background-color:#2e7d32;color:#ffffff;padding:3px 6px;border-radius:3px;font-size:11px;font-weight:bold;">MATCHED</span>' if ctx.get('gt_status') == 'MATCHED' else f'<span style="background-color:#78909c;color:#ffffff;padding:3px 6px;border-radius:3px;font-size:11px;font-weight:bold;">{ctx.get("gt_status", "PENDING")}</span>'

    stn_rows_html = ""
    for s in ctx.get('station_provenance', []):
        used_badge = '<span style="color:#2e7d32;font-weight:bold;">YES</span>' if s.get('contributed_to_consensus') == 'YES' else f'<span style="color:#c62828;font-weight:bold;">NO</span> ({s.get("exclusion_reason", "")})'
        stn_rows_html += f"""
        <tr style="border-bottom:1px solid #e0e0e0;font-size:13px;">
            <td style="padding:6px 10px;font-family:monospace;font-weight:bold;">{s['station_id']}</td>
            <td style="padding:6px 10px;">{s.get('sample_count', 0)} ({float(s.get('completeness', 1.0))*100:.0f}%)</td>
            <td style="padding:6px 10px;">{s.get('laws_valid', 'YES')}</td>
            <td style="padding:6px 10px;">{s.get('stlaf_activity', '0.0')} / {s.get('stlaf_anomaly', '0.0000')}</td>
            <td style="padding:6px 10px;font-family:monospace;">{s.get('hattori_Ar', '0.0000')}</td>
            <td style="padding:6px 10px;font-family:monospace;">{s.get('hattori_Br', '0.0000')}</td>
            <td style="padding:6px 10px;font-family:monospace;">{s.get('dca_amplitude', '0.0000')}</td>
            <td style="padding:6px 10px;font-family:monospace;font-weight:bold;">{s.get('dca_direction', '0.00')}°</td>
            <td style="padding:6px 10px;font-family:monospace;">{s.get('station_weight', '0.0000')}</td>
            <td style="padding:6px 10px;">{used_badge}</td>
        </tr>
        """
        
    jk_rows_html = ""
    for jk in ctx.get('jackknife', []):
        jk_rows_html += f"""
        <tr style="border-bottom:1px solid #e0e0e0;font-size:13px;">
            <td style="padding:6px 10px;font-family:monospace;font-weight:bold;">Without {jk['removed_station']}</td>
            <td style="padding:6px 10px;font-family:monospace;">{jk['jackknife_dca']}°</td>
            <td style="padding:6px 10px;font-family:monospace;">{jk['jackknife_R']}</td>
            <td style="padding:6px 10px;font-family:monospace;font-weight:bold;">Δ {jk['delta_dca']}°</td>
            <td style="padding:6px 10px;">{jk['influence_level']}</td>
        </tr>
        """

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>{subject_title}</title>
<style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; line-height: 1.6; color: #212121; background-color: #f8f9fa; margin: 0; padding: 20px; }}
    .container {{ max-width: 960px; margin: auto; background: #ffffff; border: 1px solid #e0e0e0; border-radius: 6px; padding: 30px; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }}
    h1, h2, h3, h4 {{ color: #0d47a1; margin-top: 24px; margin-bottom: 12px; }}
    .header {{ border-bottom: 2px solid #0d47a1; padding-bottom: 15px; margin-bottom: 25px; }}
    .card-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 20px; }}
    .card {{ background: #fafafa; border: 1px solid #eeeeee; padding: 12px; border-radius: 4px; }}
    .card-title {{ font-size: 11px; text-transform: uppercase; color: #757575; font-weight: bold; margin-bottom: 4px; }}
    .card-value {{ font-size: 18px; font-weight: bold; color: #1565c0; }}
    table {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; }}
    th {{ background-color: #f5f5f5; text-align: left; padding: 8px 10px; font-size: 12px; text-transform: uppercase; color: #616161; border-bottom: 2px solid #e0e0e0; }}
    .claim-box {{ background-color: #ede7f6; border-left: 4px solid #5e35b1; padding: 16px; margin: 24px 0; border-radius: 4px; }}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <div style="font-size:12px;color:#757575;text-transform:uppercase;letter-spacing:1px;font-weight:bold;">Precursor Seismic Intelligence System (PIMES V9.5-R)</div>
        <h1 style="margin:6px 0 10px 0;font-size:24px;">SCIENTIFIC & FORENSIC EVENT AUDIT REPORT</h1>
        <div>Event: <code>{ctx['bmkg_event_id']}</code> &nbsp;|&nbsp; State: {badge_state} &nbsp;|&nbsp; Ground Truth: {badge_gt}</div>
    </div>

    <h2>SECTION A — Executive Summary</h2>
    <div class="card-grid">
        <div class="card">
            <div class="card-title">Event Identifier</div>
            <div class="card-value" style="font-size:15px;word-break:break-all;">{ctx['bmkg_event_id']}</div>
        </div>
        <div class="card">
            <div class="card-title">Magnitude BMKG</div>
            <div class="card-value">M {ctx['magnitude']:.2f} ({ctx.get('magnitude_category_short', '')})</div>
        </div>
        <div class="card">
            <div class="card-title">Depth & Location</div>
            <div class="card-value" style="font-size:15px;">{ctx['depth_km']:.1f} km | {ctx['region'][:18]}</div>
        </div>
        <div class="card">
            <div class="card-title">DCA Consensus Direction</div>
            <div class="card-value">{ctx['dca_direction_deg']:.1f}° ({ctx.get('dca_compass', '')})</div>
        </div>
        <div class="card">
            <div class="card-title">BMKG GT Forward Bearing</div>
            <div class="card-value">{ctx['gt_bearing_deg']:.1f}° ({ctx.get('gt_compass', '')})</div>
        </div>
        <div class="card">
            <div class="card-title">Angular Difference (Δθ)</div>
            <div class="card-value">{ctx['angular_diff_deg']:.1f}°</div>
        </div>
        <div class="card">
            <div class="card-title">DCA Consensus R</div>
            <div class="card-value">R = {ctx['circular_R']:.4f}</div>
        </div>
        <div class="card">
            <div class="card-title">Active Contributors</div>
            <div class="card-value">{len(ctx.get('valid_contributors', []))} / 13 STATIONS</div>
        </div>
    </div>

    <h2>SECTION D — Station-Level Provenance & Induction Response</h2>
    <table>
        <thead>
            <tr>
                <th>Station</th>
                <th>Samples</th>
                <th>LAWS</th>
                <th>ST-LAF (Act/Anom)</th>
                <th>Ar</th>
                <th>Br</th>
                <th>Amp</th>
                <th>DCA°</th>
                <th>Weight</th>
                <th>Status</th>
            </tr>
        </thead>
        <tbody>
            {stn_rows_html}
        </tbody>
    </table>

    <h2>SECTION H — Leave-One-Station-Out (Jackknife) Sensitivity</h2>
    <table>
        <thead>
            <tr>
                <th>Omitted Station</th>
                <th>Consensus DCA</th>
                <th>Consensus R</th>
                <th>Influence (ΔDCA)</th>
                <th>Sensitivity Level</th>
            </tr>
        </thead>
        <tbody>
            {jk_rows_html}
        </tbody>
    </table>

    <div class="claim-box">
        <h3 style="color:#4a148c;margin-top:0;">CONSTITUTIONAL SCIENTIFIC CLAIM BOUNDARIES</h3>
        <p>1. <strong>DCA Direction</strong> merupakan indikator arah respons geomagnetik regional, <strong>bukan azimut penunjuk episentrum gempa deterministik</strong>.</p>
        <p>2. <strong>P_fused dan P_peak</strong> merupakan operational decision scores dan <strong>bukan probabilitas gempa terkalibrasi</strong>.</p>
        <p>3. <strong>Ground Truth matching</strong> menunjukkan event-level correspondence dan <strong>bukan bukti hubungan kausalitas precursor-gempa</strong>.</p>
    </div>
</div>
</body>
</html>
"""
    return html, subject_title

def render_email_plaintext(ctx, all_events_summary):
    lines = [
        "=" * 78,
        "PIMES V9.5-R — SCIENTIFIC & FORENSIC EVENT AUDIT REPORT",
        "=" * 78,
        f"Event ID       : {ctx['bmkg_event_id']}",
        f"Origin Time    : {ctx.get('origin_time_wib', '')} ({ctx.get('origin_time_utc', '')})",
        f"Region         : {ctx['region']}",
        f"Magnitude      : M {ctx['magnitude']:.2f} ({ctx.get('magnitude_category_short', '')}) [Ground Truth-Derived]",
        f"Depth          : {ctx['depth_km']:.1f} km",
        f"Operational    : {ctx.get('system_state', '')}",
        f"Ground Truth   : {ctx.get('gt_status', '')}",
        "",
        f"DCA Direction  : {ctx['dca_direction_deg']:.1f}° ({ctx.get('dca_compass', '')})",
        f"GT Bearing     : {ctx['gt_bearing_deg']:.1f}° ({ctx.get('gt_compass', '')})",
        f"Angular Diff   : {ctx['angular_diff_deg']:.1f}°",
        f"Contributors   : {len(ctx.get('valid_contributors', []))}/13 ({' '.join(ctx.get('valid_contributors', []))})",
        "=" * 78
    ]
    return "\n".join(lines)
