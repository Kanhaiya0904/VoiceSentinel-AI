"""Metadata-only exports over a bounded snapshot. PDF is an optional extra."""
import csv
import io
from src.workspace.overview import summarize


def csv_report(rows):
    out=io.StringIO(newline='')
    writer=csv.writer(out)
    writer.writerow(['audit_id','utc_timestamp','operator','status','risk_score','findings','review_state'])
    for r in rows:
        e=r['evidence']
        writer.writerow([r['id'],r['created_at'],r['actor'],e['status'],e['risk_score'],len(e['findings']),'resolved' if r['review'] else 'pending' if e['review_required'] else 'not_required'])
    return out.getvalue()


def pdf_report(rows,limit):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from xml.sax.saxutils import escape
    out=io.BytesIO(); s=summarize(rows,limit); styles=getSampleStyleSheet()
    story=[Paragraph('VoiceSentinel AI | Security audit report',styles['Title']),Paragraph('Synthetic evaluation data. Metadata only; not a regulatory certification.',styles['Normal']),Spacer(1,12),Paragraph(f"Generated UTC: {escape(s['generated_at'])} | Latest {limit} audits | Truncated: {s['truncated']}",styles['Normal']),Spacer(1,12)]
    def table(data,widths):
        t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#28332a')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTSIZE',(0,0),(-1,-1),9),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#edf0e8')]),('BOTTOMPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),4)]));return t
    story += [table([['Metric','Count']]+[[k.replace('_',' ').title(),str(v)] for k,v in s['counts'].items()],[270,100]),Spacer(1,16),Paragraph('Finding severity',styles['Heading2']),table([['Severity','Count']]+[[k,str(v)] for k,v in s['severity'].items()],[270,100]),Spacer(1,16),Paragraph('Recent audit records (up to 12)',styles['Heading2']),table([['Audit ID (prefix)','UTC date','Status','Risk','Review']]+[[r['id'][:17],r['created_at'][:10],r['status'],str(r['risk_score']),r['review_state']] for r in s['recent']],[120,75,65,40,90])]
    def footer(canvas,doc):
        canvas.setFont('Helvetica',9);canvas.drawString(40,30,'VoiceSentinel AI | All rights reserved by Kanhaiya.');canvas.drawRightString(A4[0]-40,30,str(doc.page))
    SimpleDocTemplate(out,pagesize=A4,rightMargin=40,leftMargin=40,topMargin=40,bottomMargin=48,title='VoiceSentinel audit report').build(story,onFirstPage=footer,onLaterPages=footer)
    return out.getvalue()
