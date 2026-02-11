import streamlit as st
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import inch
import io

# --- CONFIGURATION (Tax Slabs FY 2025-26 New Regime) ---
STD_DEDUCTION = 75000
REBATE_LIMIT = 1200000  # Income up to 12L is tax-free u/s 87A

def calculate_tax_new_regime(taxable_income):
    if taxable_income <= REBATE_LIMIT:
        return 0, 0
    
    tax = 0
    remaining = taxable_income
    
    # Slabs
    slabs = [
        (400000, 0.00), # 0-4L
        (400000, 0.05), # 4-8L
        (400000, 0.10), # 8-12L
        (400000, 0.15), # 12-16L
        (400000, 0.20), # 16-20L
        (400000, 0.25), # 20-24L
    ]
    
    for limit, rate in slabs:
        if remaining <= 0: break
        chunk = min(remaining, limit)
        tax += chunk * rate
        remaining -= chunk
        
    if remaining > 0:
        tax += remaining * 0.30
        
    cess = tax * 0.04
    return tax, cess

def create_pdf(emp_data, rows, totals, calc, pension_type, pran, ehrms):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    
    # Header
    header = Paragraph(f"<b>INCOME TAX COMPUTATION SHEET (FY 2025-26)</b><br/>"
                       f"<font size=10>Regime: NEW TAX REGIME | Assessment Year: 2026-27</font>", styles['Title'])
    elements.append(header)
    elements.append(Spacer(1, 10))
    
    # Employee Details
    data_info = [
        [f"Name: {emp_data.get('EMPLOYEE NAME', '')}", f"Designation: {emp_data.get('DES.', '')}"],
        [f"EHRMS: {ehrms}", f"PAN: {emp_data.get('PAN NUMBER', '')}"],
        [f"Pension Type: {pension_type}", f"PRAN: {pran}"],
        [f"School: {emp_data.get('SCHOOL NAME', '')}", f"DOB: {emp_data.get('DOB', '')}"]
    ]
    t_info = Table(data_info, colWidths=[3.5*inch, 3.5*inch])
    t_info.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('BACKGROUND', (0,0), (-1,-1), colors.whitesmoke),
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica-Bold'),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(t_info)
    elements.append(Spacer(1, 15))
    
    # Salary Table
    headers = ['Month', 'Basic', 'DA', 'HRA', 'Gross', pension_type, 'GIS', 'TDS']
    # Add footer to rows for the table
    footer = ['TOTAL', 
              f"{totals['basic']:,.0f}", f"{totals['da']:,.0f}", f"{totals['hra']:,.0f}", 
              f"{totals['gross']:,.0f}", f"{totals['pf']:,.0f}", f"{totals['gis']:,.0f}", 
              f"{totals['tds']:,.0f}"]
    
    table_data = [headers] + rows + [footer]
    t_sal = Table(table_data, colWidths=[0.8*inch, 0.8*inch, 0.8*inch, 0.8*inch, 1.0*inch, 0.8*inch, 0.6*inch, 0.8*inch])
    t_sal.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
        ('BACKGROUND', (0,-1), (-1,-1), colors.lightgrey),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTNAME', (0,-1), (-1,-1), 'Helvetica-Bold'),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
        ('FONTSIZE', (0,0), (-1,-1), 8),
    ]))
    elements.append(t_sal)
    elements.append(Spacer(1, 15))
    
    # Calculation Table
    c = calc
    calc_rows = [
        ["PARTICULARS", "AMOUNT (Rs.)"],
        ["Gross Salary", f"{totals['gross']:,.0f}"],
        ["Add: Bonus", f"{c['bonus']:,.0f}"],
        ["Add: DA Arrears", f"{c['arrears']:,.0f}"],
        ["<b>Total Gross Income</b>", f"<b>{c['final_gross']:,.0f}</b>"],
        ["Less: Standard Deduction", f"(-) {STD_DEDUCTION:,.0f}"],
        ["<b>Net Taxable Income</b>", f"<b>{c['taxable']:,.0f}</b>"],
        ["", ""],
        ["Tax on Income", f"{c['tax']:,.0f}"],
        ["Add: Cess (4%)", f"{c['cess']:,.0f}"],
        ["<b>Total Tax Liability</b>", f"<b>{c['total_liab']:,.0f}</b>"],
        ["Less: TDS Deducted", f"(-) {totals['tds']:,.0f}"],
        ["<b>Net Payable / (Refund)</b>", f"<b>{c['net_pay']:,.0f}</b>"]
    ]
    t_calc = Table(calc_rows, colWidths=[4*inch, 2*inch])
    t_calc.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
        ('FONTNAME', (0,4), (-1,4), 'Helvetica-Bold'),
        ('FONTNAME', (0,6), (-1,6), 'Helvetica-Bold'),
        ('FONTNAME', (0,10), (-1,10), 'Helvetica-Bold'),
        ('FONTNAME', (0,12), (-1,12), 'Helvetica-Bold'),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    elements.append(t_calc)
    
    # Signature
    elements.append(Spacer(1, 30))
    t_sig = Table([["Signature of Employee", "Signature of DDO/BEO"]], colWidths=[3.5*inch, 3.5*inch])
    elements.append(t_sig)
    
    doc.build(elements)
    buffer.seek(0)
    return buffer

# --- STREAMLIT APP UI ---
st.set_page_config(page_title="Tax Sheet Generator", layout="wide")

st.title("📄 Teacher Tax Sheet Generator (2025-26)")
st.write("Upload your `SalData.csv` file and enter your EHRMS code to generate the tax sheet.")

# Sidebar Inputs
with st.sidebar:
    st.header("1. Upload Data")
    uploaded_file = st.file_uploader("Upload SalData.csv", type=['csv'])
    
    st.header("2. Employee Details")
    ehrms_input = st.text_input("Enter EHRMS Code")
    pension_type = st.selectbox("Pension Type", ["NPS", "OPS"])
    pran_input = st.text_input("PRAN (Optional)")
    
    if not pran_input:
        pran_input = "N/A"

if uploaded_file and ehrms_input:
    try:
        # Load Data
        df = pd.read_csv(uploaded_file, header=1)
        df['EHRMS CODE'] = df['EHRMS CODE'].astype(str)
        ehrms_input = str(ehrms_input).strip()
        
        employee = df[df['EHRMS CODE'] == ehrms_input]
        
        if employee.empty:
            st.error(f"❌ EHRMS Code {ehrms_input} not found in the file.")
        else:
            emp_data = employee.iloc[0]
            st.success(f"✅ Found: **{emp_data.get('EMPLOYEE NAME')}** ({emp_data.get('SCHOOL NAME')})")
            
            # Process Data
            months = ["Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb"]
            row_vals = emp_data.values
            salary_rows = []
            totals = {'basic':0, 'da':0, 'hra':0, 'gross':0, 'pf':0, 'gis':0, 'tds':0}
            
            start_col, stride = 10, 11
            
            for i, m in enumerate(months):
                idx = start_col + (i * stride)
                def safe(x): 
                    try: return float(x) if pd.notnull(x) and str(x).strip() != '' else 0.0
                    except: return 0.0
                
                b = safe(row_vals[idx])
                d = safe(row_vals[idx+1])
                h = safe(row_vals[idx+2])
                oth = safe(row_vals[idx+3])
                g = b + d + h + oth
                pf = safe(row_vals[idx+6])
                gis = safe(row_vals[idx+7])
                tds = safe(row_vals[idx+8])
                
                salary_rows.append([m, f"{b:,.0f}", f"{d:,.0f}", f"{h:,.0f}", f"{g:,.0f}", f"{pf:,.0f}", f"{gis:,.0f}", f"{tds:,.0f}"])
                
                totals['basic'] += b
                totals['da'] += d
                totals['hra'] += h
                totals['gross'] += g
                totals['pf'] += pf
                totals['gis'] += gis
                totals['tds'] += tds

            # Calc
            bonus = safe(emp_data.get('Bonus', 0))
            arrears = safe(row_vals[142]) + safe(row_vals[144])
            final_gross = totals['gross'] + bonus + arrears
            taxable = max(0, final_gross - STD_DEDUCTION)
            tax, cess = calculate_tax_new_regime(taxable)
            total_liab = tax + cess
            net_pay = max(0, total_liab - totals['tds'])
            
            calc_summary = {
                'bonus': bonus, 'arrears': arrears, 'final_gross': final_gross,
                'taxable': taxable, 'tax': tax, 'cess': cess, 'total_liab': total_liab, 'net_pay': net_pay
            }
            
            # Display Preview
            col1, col2 = st.columns(2)
            with col1:
                st.subheader("Calculation Summary")
                st.write(f"**Total Gross Salary:** ₹{totals['gross']:,.0f}")
                st.write(f"**Total Arrears + Bonus:** ₹{arrears + bonus:,.0f}")
                st.write(f"**Net Taxable Income:** ₹{taxable:,.0f}")
            with col2:
                st.subheader("Tax Liability")
                st.write(f"**Total Tax:** ₹{total_liab:,.0f}")
                st.write(f"**TDS Deducted:** ₹{totals['tds']:,.0f}")
                st.metric("Net Payable", f"₹{net_pay:,.0f}")

            # Generate PDF
            pdf_bytes = create_pdf(emp_data, salary_rows, totals, calc_summary, pension_type, pran_input, ehrms_input)
            
            st.download_button(
                label="📥 Download Tax Sheet PDF",
                data=pdf_bytes,
                file_name=f"TaxSheet_{ehrms_input}.pdf",
                mime="application/pdf"
            )

    except Exception as e:
        st.error(f"Error processing file: {e}")
else:
    st.info("Please upload the 'SalData.csv' file and enter an EHRMS code in the sidebar.")