import streamlit as st
import pandas as pd

# 1. Config & Mobile Friendly Setup
st.set_page_config(page_title="CMS CPT Billing Engine", layout="centered")
st.title("🏥 CPT Code Verification & OPPS Billing Audit Tool")
st.markdown("Verify code parameters and check payability configurations under Medicare guidelines.")
st.markdown("---")

# 2. Hardcoded CMS OPPS Status Indicator Logic
OPPS_REGISTRY = {
    "A": {"Payable": "NO", "Reason": "Paid under a fee schedule or payment system other than OPPS (e.g., Lab, Therapy)."},
    "B": {"Payable": "NO", "Reason": "Codes not recognized by OPPS when submitted on an outpatient hospital Part B bill."},
    "C": {"Payable": "NO (Inpatient Only)", "Reason": "Inpatient-only procedure. Medicare will not pay for this under OPPS."},
    "D": {"Payable": "NO", "Reason": "Discontinued code. Not paid under any system."},
    "E1": {"Payable": "NO", "Reason": "Items/services not covered by Medicare based on statutory exclusions."},
    "E2": {"Payable": "NO", "Reason": "Items/services not covered by Medicare based on lack of FDA approval."},
    "G": {"Payable": "YES", "Reason": "Pass-through drugs and biologicals. Paid separately under OPPS."},
    "H": {"Payable": "YES", "Reason": "Pass-through device categories. Cost-based pass-through payment."},
    "J1": {"Payable": "YES (Comprehensive APC)", "Reason": "HOPD comprehensive single payment for primary service and all adjunctive items."},
    "J2": {"Payable": "YES (Comprehensive APC)", "Reason": "HOPD comprehensive payment for certain outpatient observation combinations."},
    "K": {"Payable": "YES", "Reason": "Non-pass-through drugs/biologicals. Paid separately under OPPS."},
    "N": {"Payable": "NO (Packaged)", "Reason": "Payment is packaged directly into primary APC rates. No separate payment."},
    "Q1": {"Payable": "CONDITIONAL", "Reason": "STVX-packaged. Packaged if billed with an 'S', 'T', 'V', or 'X' code."},
    "Q2": {"Payable": "CONDITIONAL", "Reason": "T-packaged. Packaged if billed on the same date as a status 'T' code."},
    "S": {"Payable": "YES", "Reason": "Significant procedure. Paid separately under OPPS; exempt from discounting."},
    "T": {"Payable": "YES", "Reason": "Significant procedure. Paid separately; subject to a 50% multiple procedure discount."},
    "V": {"Payable": "YES", "Reason": "Medical visit. Evaluated as a standard clinic or emergency department visit."}
}

st.subheader("📁 Step 1: Upload Your Data Sheet")
uploaded_file = st.file_uploader("Upload 'code2111.xlsx' or any CMS Addendum B file here:", type=["xlsx", "csv"])

if uploaded_file is not None:
    try:
        # Secure file reading optimization
        if uploaded_file.name.endswith('.csv'):
            df_raw = pd.read_csv(uploaded_file, header=0)
        else:
            df_raw = pd.read_excel(uploaded_file, sheet_name=0, header=0, engine='openpyxl')
            
        df_raw.columns = df_raw.columns.astype(str).str.strip()
        
        # Verify baseline headers exist securely
        has_cpt = 'CPT' in df_raw.columns
        has_si = 'Status indicator' in df_raw.columns
        
        if has_cpt and has_si:
            master_df = df_raw[['CPT', 'Status indicator']].copy()
            master_df.rename(columns={'Status indicator': 'SI'}, inplace=True)
            master_df['CPT'] = master_df['CPT'].astype(str).str.strip()
            master_df['SI'] = master_df['SI'].astype(str).str.strip()
            
            desc_col = [c for c in df_raw.columns if 'desc' in c.lower()]
            master_df['Description'] = df_raw[desc_col[0]].astype(str).str.strip() if desc_col else "N/A"
                
            st.success(f"📊 Loaded {len(master_df)} CPT code entries cleanly!")
            st.markdown("---")
            
            st.subheader("🔍 Step 2: Run Multi-Code Audit")
            user_input = st.text_input("Type CPT codes separated by commas (e.g., 99291, 97161):", "")
            
            if user_input:
                input_codes = [c.strip() for c in user_input.replace(',', ' ').split() if c.strip()]
                results = []
                for code in input_codes:
                    match = master_df[master_df['CPT'] == str(code)]
                    if not match.empty:
                        row = match.iloc[0]
                        si = row['SI']
                        cms_rule = OPPS_REGISTRY.get(si, {"Payable": "UNKNOWN", "Reason": f"Status code '{si}' details apply."})
                        results.append([code, row['Description'], si, cms_rule["Payable"], cms_rule["Reason"]])
                    else:
                        results.append([code, "NOT FOUND", "NOT FOUND", "N/A", "This code doesn't exist in the sheet data."])
                
                st.markdown("### 📋 Audit Results:")
                res_df = pd.DataFrame(results, columns=["CPT Code", "Description", "Status Indicator", "Is OPPS Payable?", "Logic / Policy Explanation"])
                st.dataframe(res_df, use_container_width=True)
        else:
            st.error(f"Headers must be 'CPT' and 'Status indicator'. Found: {list(df_raw.columns)}")
    except Exception as e:
        st.error(f"Error reading file structure: {e}")
else:
    st.info("👋 Awaiting spreadsheet upload to unlock the analysis window panel.")
