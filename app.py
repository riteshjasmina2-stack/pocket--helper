import streamlit as st
import secrets
import string
import json
import ast
import operator
import urllib.parse
import uuid

st.set_page_config(page_title="Pocket Helper", page_icon="📱", layout="centered")

# PIN - change 1234 to your PIN
APP_PIN = "1234"

# --- Initialize Session State ---
if "unlocked" not in st.session_state:
    st.session_state.unlocked = False
if "tasks" not in st.session_state:
    st.session_state.tasks = []
if "expenses" not in st.session_state:
    st.session_state.expenses = []
if "note" not in st.session_state:
    st.session_state.note = ""

# --- Safe Math Evaluator (replaces eval) ---
OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

def safe_eval(expr: str):
    def _eval(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        elif isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](_eval(node.left), _eval(node.right))
        elif isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
            return OPERATORS[type(node.op)](_eval(node.operand))
        else:
            raise ValueError("Unsupported operation")
    parsed = ast.parse(expr, mode="eval")
    return _eval(parsed.body)

# --- Translations ---
TEXT = {
    "English": {
        "tabs": ["Tasks", "Expense", "Notes", "Tools"],
        "tasks_hdr": "✅ Tasks",
        "exp_hdr": "💰 Expense + Chart",
        "notes_hdr": "📝 Notes",
        "calc_hdr": "🧮 Calculator",
        "pwd_hdr": "🔐 Password Generator",
        "bkp_hdr": "💾 Backup & Restore",
    },
    "Hindi": {
        "tabs": ["कार्य", "खर्च", "नोट्स", "टूल्स"],
        "tasks_hdr": "✅ कार्य",
        "exp_hdr": "💰 खर्च + चार्ट",
        "notes_hdr": "📝 नोट्स",
        "calc_hdr": "🧮 कैलकुलेटर",
        "pwd_hdr": "🔐 पासवर्ड जनरेटर",
        "bkp_hdr": "💾 बैकअप और रिस्टोर",
    },
    "Gujarati": {
        "tabs": ["કાર્યો", "ખર્ચ", "નોંધો", "ટૂલ્સ"],
        "tasks_hdr": "✅ કાર્યો",
        "exp_hdr": "💰 ખર્ચ + ચાર્ટ",
        "notes_hdr": "📝 નોંધો",
        "calc_hdr": "🧮 કેલ્ક્યુલેટર",
        "pwd_hdr": "🔐 પાસવર્ડ જનરેટર",
        "bkp_hdr": "💾 બેકઅપ અને રિસ્ટોર",
    },
}

# --- Lock Screen ---
if not st.session_state.unlocked:
    st.title("📱 Pocket Helper")
    with st.form("pin_form"):
        pin = st.text_input("Enter 4-digit PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Open App", use_container_width=True)
        if submitted:
            if pin == APP_PIN:
                st.session_state.unlocked = True
                st.rerun()
            else:
                st.error("Wrong PIN")
    st.stop()

# --- Main App ---
col_title, col_lang = st.columns([3, 1])
with col_title:
    st.title("📱 Pocket Helper")
with col_lang:
    lang = st.selectbox("Language", ["English", "Hindi", "Gujarati"], label_visibility="collapsed")

t = TEXT[lang]
tab1, tab2, tab3, tab4 = st.tabs(t["tabs"])

# --- Tab 1: Tasks ---
with tab1:
    st.header(t["tasks_hdr"])
    with st.form("add_task_form", clear_on_submit=True):
        new_task = st.text_input("Write task")
        if st.form_submit_button("Add Task"):
            if new_task.strip():
                st.session_state.tasks.append({
                    "id": str(uuid.uuid4()),
                    "text": new_task.strip(),
                    "done": False
                })
                st.rerun()

    search = st.text_input("Search tasks")
    for i, task in enumerate(st.session_state.tasks):
        # Backwards compatibility for old backups without 'id'
        if "id" not in task:
            task["id"] = str(uuid.uuid4())
        if search.lower() in task["text"].lower():
            col1, col2 = st.columns([4, 1])
            done = col1.checkbox(task["text"], value=task["done"], key=f"task_{task['id']}")
            if done != task["done"]:
                st.session_state.tasks[i]["done"] = done
            if col2.button("Delete", key=f"del_{task['id']}"):
                st.session_state.tasks.pop(i)
                st.rerun()

# --- Tab 2: Expenses ---
with tab2:
    st.header(t["exp_hdr"])
    with st.form("add_expense_form", clear_on_submit=True):
        c1, c2 = st.columns(2)
        amount = c1.number_input("Amount ₹", min_value=0, step=10)
        category = c2.selectbox("Category", ["Food", "Travel", "Shopping", "Study", "Other"])
        if st.form_submit_button("Add Expense"):
            if amount > 0:
                st.session_state.expenses.append({"amt": amount, "cat": category})
                st.rerun()

    total = sum(e["amt"] for e in st.session_state.expenses)
    st.metric("Total Expense", f"₹{total}")

    if st.session_state.expenses:
        chart = {}
        for e in st.session_state.expenses:
            chart[e["cat"]] = chart.get(e["cat"], 0) + e["amt"]
        st.bar_chart(chart)
        st.dataframe(
            st.session_state.expenses,
            column_config={"amt": "Amount (₹)", "cat": "Category"},
            use_container_width=True,
            hide_index=True,
        )
        if st.button("Clear Expenses"):
            st.session_state.expenses = []
            st.rerun()

# --- Tab 3: Notes ---
with tab3:
    st.header(t["notes_hdr"])
    note = st.text_area("Write note", value=st.session_state.note, height=150)
    if st.button("Save Note"):
        st.session_state.note = note
        st.success("Note saved!")

    share_text = note.strip() or "\n".join(f"- {task['text']}" for task in st.session_state.tasks)
    if share_text:
        url = "https://wa.me/?text=" + urllib.parse.quote(share_text)
        st.link_button("Share on WhatsApp", url)

# --- Tab 4: Tools ---
with tab4:
    st.header(t["calc_hdr"])
    calc = st.text_input("Example: 25*4+10")
    if st.button("Calculate"):
        if calc.strip():
            try:
                result = safe_eval(calc.strip())
                st.success(f"Answer: {result}")
            except Exception:
                st.error("Invalid expression. Use numbers and + - * / % ( )")

    st.header(t["pwd_hdr"])
    pwd_len = st.slider("Password length", 8, 32, 14)
    if st.button("Generate Password"):
        chars = string.ascii_letters + string.digits + "@#!$"
        st.code("".join(secrets.choice(chars) for _ in range(pwd_len)))

    st.header(t["bkp_hdr"])
    backup = json.dumps({
        "tasks": st.session_state.tasks,
        "expenses": st.session_state.expenses,
        "note": st.session_state.note
    }, indent=2)
    st.download_button(
        "Export Backup",
        backup,
        file_name="pocket-helper-backup.json",
        mime="application/json"
    )

    uploaded = st.file_uploader("Import Backup (.json)", type=["json"])
    if uploaded is not None:
        if st.button("Restore Data"):
            try:
                data = json.load(uploaded)
                st.session_state.tasks = data.get("tasks", [])
                st.session_state.expenses = data.get("expenses", [])
                st.session_state.note = data.get("note", "")
                st.success("Backup restored!")
                st.rerun()
            except Exception:
                st.error("Invalid backup file.")

st.divider()
if st.button("🔒 Lock App", use_container_width=True):
    st.session_state.unlocked = False
    st.rerun()
