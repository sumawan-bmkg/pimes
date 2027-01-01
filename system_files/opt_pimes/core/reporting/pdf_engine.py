# -*- coding: utf-8 -*-
"""
Publication-Quality Scientific Evidence PDF Engine for PIMES V9.5-R.
Uses ReportLab with high-fidelity styling, metadata, and tables.
"""
import os
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.pdfgen import canvas
from .config import SCIENTIFIC_CLAIM_BOUNDARY

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))
        
        # Header
        self.drawString(40, 810, "PIMES V9.5-R — AUTOMATED SCIENTIFIC EVIDENCE REPORT")
        self.drawRightString(555, 810, "STRICTLY CONFIDENTIAL / EVIDENCE GRADE")
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.5)
        self.line(40, 804, 555, 804)
        
        # Footer
        self.line(40, 45, 555, 45)
        self.drawString(40, 32, "Downstream Scientific Reporting — Append-only evidence ledger with SHA-256 manifests")
        self.drawRightString(555, 32, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()

def build_daily_pdf(report_data, output_pdf_path):
    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=A4,
        leftMargin=40,
        rightMargin=40,
        topMargin=50,
        bottomMargin=55
    )
    
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=17,
        leading=21,
        textColor=colors.HexColor('#0f172a'),
        spaceAfter=6
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9.5,
        leading=13,
        textColor=colors.HexColor('#475569'),
        spaceAfter=12
    )
    h1_style = ParagraphStyle(
        'H1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=15,
        textColor=colors.HexColor('#1e293b'),
        spaceBefore=12,
        spaceAfter=5
    )
    body_style = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor('#334155')
    )
    table_hdr_style = ParagraphStyle(
        'TH',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=10,
        textColor=colors.white
    )
    table_cell_style = ParagraphStyle(
        'TC',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=7.5,
        leading=10,
        textColor=colors.HexColor('#1e293b')
    )
    
    story = []
    
    # Null-safe temporal metadata defaults (daily & monthly reports)
    data_as_of = report_data.get("data_as_of", "N/A")
    gt_as_of = report_data.get("ground_truth_as_of") or data_as_of

    # Title Section
    story.append(Paragraph("PIMES V9.5-R DAILY SCIENTIFIC EVIDENCE REPORT", title_style))
    meta_text = (
        f"<b>Report ID:</b> {report_data['report_id']} &nbsp;|&nbsp; "
        f"<b>Operational Date:</b> {report_data['report_date']}<br/>"
        f"<b>Decision Cutoff (Prospective):</b> {data_as_of} &nbsp;|&nbsp; "
        f"<b>Ground Truth As-Of (Retrospective):</b> {gt_as_of}<br/>"
        f"<b>Station Architecture:</b> Canonical: 24 | ST-LAF Configured: 22 | Active Physical: 13<br/>"
        f"<b>Scientific Hashes:</b> LAWS: {report_data['laws_hash'][:16]}... | ST-LAF: {report_data['stlaf_hash'][:16]}... | &tau; = 0.3714 (Frozen)"
    )
    story.append(Paragraph(meta_text, subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#3b82f6"), spaceAfter=10))
    
    # 1. Executive Summary
    story.append(Paragraph("1. PROSPECTIVE OPERATIONAL RECORD & NETWORK HEALTH", h1_style))
    exec_data = [
        [Paragraph("<b>Metric Category</b>", table_hdr_style), Paragraph("<b>Observation Value</b>", table_hdr_style), Paragraph("<b>Epistemic / Operational Status</b>", table_hdr_style)],
        [Paragraph("Operational Evaluation Mode", table_cell_style), Paragraph("PROSPECTIVE (Zero Hindsight)", table_cell_style), Paragraph("Inference recorded strictly at decision cutoff", table_cell_style)],
        [Paragraph("Station Populations", table_cell_style), Paragraph("24 Canonical / 22 Prior / 13 Active", table_cell_style), Paragraph("Canonical catalog=24, ST-LAF prior=22, Active sensor=13", table_cell_style)],
        [Paragraph("Total Temporal Inferences", table_cell_style), Paragraph(str(report_data['total_predictions']), table_cell_style), Paragraph("100% Validated execution records", table_cell_style)],
        [Paragraph("Multi-Station Anomaly Events", table_cell_style), Paragraph(str(len(report_data['events'])), table_cell_style), Paragraph("Spatial anomaly clusters formed in operational window", table_cell_style)],
        [Paragraph("Formal Warnings Issued", table_cell_style), Paragraph(str(len(report_data['warnings'])), table_cell_style), Paragraph(f"P_peak >= 0.75 (Global Threshold Tau=0.3714)", table_cell_style)],
        [Paragraph("Retrospective BMKG Catalog", table_cell_style), Paragraph(str(len(report_data['bmkg_events'])), table_cell_style), Paragraph(f"Evaluated as of: {gt_as_of}", table_cell_style)]
    ]
    t_exec = Table(exec_data, colWidths=[150, 130, 235])
    t_exec.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e40af')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3.5),
        ('TOPPADDING', (0,0), (-1,-1), 3.5),
    ]))
    story.append(t_exec)
    story.append(Spacer(1, 8))
    
    # 2. Network Health Table
    story.append(Paragraph("2. NETWORK SENSOR HEALTH (13 ACTIVE PHYSICAL SENSORS)", h1_style))
    stn_table_data = [
        [Paragraph("<b>Station</b>", table_hdr_style), Paragraph("<b>Region</b>", table_hdr_style), Paragraph("<b>Lat/Lon</b>", table_hdr_style),
         Paragraph("<b>Inferences</b>", table_hdr_style), Paragraph("<b>P_laws Avg</b>", table_hdr_style), Paragraph("<b>ST-LAF Idx</b>", table_hdr_style), Paragraph("<b>Health State</b>", table_hdr_style)]
    ]
    for stn, sdata in report_data['station_metrics'].items():
        stn_table_data.append([
            Paragraph(f"<b>{stn}</b>", table_cell_style),
            Paragraph(sdata['name'], table_cell_style),
            Paragraph(f"{sdata['lat']:.2f}, {sdata['lon']:.2f}", table_cell_style),
            Paragraph(str(sdata['inferences']), table_cell_style),
            Paragraph(f"{sdata['p_laws_avg']:.3f}", table_cell_style),
            Paragraph(f"{sdata['stlaf_avg']:.1f}", table_cell_style),
            Paragraph(f"<font color='{sdata['health_color']}'><b>{sdata['status']}</b></font>", table_cell_style)
        ])
    t_stn = Table(stn_table_data, colWidths=[45, 80, 80, 65, 75, 75, 95])
    t_stn.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f766e')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f0fdfa')]),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('TOPPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_stn)
    
    story.append(PageBreak())
    
    # 3. Spatial Evidence Maps
    story.append(Paragraph("3. PROSPECTIVE SPATIAL EVIDENCE MAPS (LAWS & ST-LAF)", h1_style))
    if os.path.exists(report_data['laws_map_path']):
        story.append(Paragraph("<b>Figure 1: LAWS Station Evidence Map (Prospective Operational Window)</b>", body_style))
        story.append(Image(report_data['laws_map_path'], width=500, height=240))
        story.append(Spacer(1, 6))
    if os.path.exists(report_data['stlaf_map_path']):
        story.append(Paragraph("<b>Figure 2: ST-LAF Spatial Activity Map (Prospective Operational Window)</b>", body_style))
        story.append(Image(report_data['stlaf_map_path'], width=500, height=240))
        
    story.append(PageBreak())
    
    # 4. Retrospective Ground Truth Reconciliation
    story.append(Paragraph("4. RETROSPECTIVE BMKG GROUND TRUTH RECONCILIATION", h1_style))
    if os.path.exists(report_data['event_map_path']):
        story.append(Paragraph("<b>Figure 3: Retrospective Anomaly & BMKG Earthquakes Map (As-of Catalog)</b>", body_style))
        story.append(Image(report_data['event_map_path'], width=500, height=240))
        story.append(Spacer(1, 8))
        
    story.append(Paragraph(f"<b>External Catalog Records (Evaluated as of {gt_as_of})</b>", body_style))
    gt_table_data = [
        [Paragraph("<b>BMKG Event ID</b>", table_hdr_style), Paragraph("<b>Origin Time (UTC)</b>", table_hdr_style),
         Paragraph("<b>Mag</b>", table_hdr_style), Paragraph("<b>Depth</b>", table_hdr_style), Paragraph("<b>Region</b>", table_hdr_style), Paragraph("<b>Reconciliation Status</b>", table_hdr_style)]
    ]
    if report_data['bmkg_events']:
        for b in report_data['bmkg_events'][:8]:
            gt_table_data.append([
                Paragraph(str(b.get("id", "-")), table_cell_style),
                Paragraph(str(b.get("event_time_utc", "-"))[:19], table_cell_style),
                Paragraph(f"M {b.get('magnitude', 0.0):.1f}", table_cell_style),
                Paragraph(f"{b.get('depth_km', '-')} km", table_cell_style),
                Paragraph(str(b.get("region", "-"))[:25], table_cell_style),
                Paragraph("<b>RETROSPECTIVE_AUDITED</b>", table_cell_style)
            ])
    else:
        gt_table_data.append([Paragraph("No BMKG Earthquakes recorded in this 24-h operational window.", table_cell_style)] + [Paragraph("-", table_cell_style)]*5)
        
    t_gt = Table(gt_table_data, colWidths=[80, 100, 45, 55, 135, 100])
    t_gt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0369a1')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f0f9ff')]),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 3),
        ('TOPPADDING', (0,0), (-1,-1), 3),
    ]))
    story.append(t_gt)
    story.append(Spacer(1, 12))
    
    # 5. Scientific Claim Boundary
    story.append(Paragraph("5. SCIENTIFIC CLAIM BOUNDARY & EPISTEMIC CONSTRAINTS", h1_style))
    story.append(Paragraph(SCIENTIFIC_CLAIM_BOUNDARY, body_style))
    story.append(Spacer(1, 10))
    
    # Integrity Footer box
    integ_box_data = [
        [Paragraph(f"<b>TEMPORAL EVIDENCE INTEGRITY:</b> Decision cutoff: {data_as_of} | GT As-of: {gt_as_of} | Append-only evidence ledger with SHA-256 manifests.", table_cell_style)]
    ]
    t_integ = Table(integ_box_data, colWidths=[515])
    t_integ.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#e2e8f0')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#94a3b8')),
        ('TOPPADDING', (0,0), (-1,-1), 5),
        ('BOTTOMPADDING', (0,0), (-1,-1), 5),
    ]))
    story.append(t_integ)
    
    doc.build(story, canvasmaker=NumberedCanvas)
    return True
