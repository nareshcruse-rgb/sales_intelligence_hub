
# Sales Intelligence Hub - Extended Version
# Features:
# Login (plain password)
# Role Based Access (Super Admin/Admin)
# Dashboard KPI
# Add Sales
# Add Payment Split
# Sales Report
# Pending Payments
# Sales Status
# Branch Analytics
# Payment Method Summary
# Monthly Trends
# SQL Analytics

import streamlit as st
import pandas as pd
import mysql.connector

st.set_page_config(page_title="Sales Intelligence Hub", layout="wide")

def get_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="your_password",
        database="sales_intelligence_hub"
    )

def authenticate(username, password):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        "SELECT * FROM users WHERE username=%s AND password=%s",
        (username, password)
    )
    user = cur.fetchone()
    conn.close()
    return user

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "user" not in st.session_state:
    st.session_state.user = None

if not st.session_state.logged_in:

    st.title("Sales Intelligence Hub Login")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):
        user = authenticate(username, password)

        if user:
            st.session_state.logged_in = True
            st.session_state.user = user
            st.rerun()
        else:
            st.error("Invalid Credentials")

    st.stop()

user = st.session_state.user

st.sidebar.title("Sales Intelligence Hub")

page = st.sidebar.radio(
    "Navigation",
    [
        "Dashboard KPI",
        "Add Sales",
        "Add Payment Split",
        "Sales Report",
        "Pending Payments",
        "Sales Status",
        "Branch Analytics",
        "Payment Method Summary",
        "Monthly Trends",
        "SQL Analytics"
    ]
)

if st.sidebar.button("Logout"):
    st.session_state.logged_in = False
    st.session_state.user = None
    st.rerun()

conn = get_connection()

role = user["role"]
branch_id = user["branch_id"]

if page == "Dashboard KPI":

    st.title("Financial KPI Dashboard")

    if role == "Super Admin":
        q = """
        SELECT
        IFNULL(SUM(gross_sales),0) total_sales,
        IFNULL(SUM(received_amount),0) total_received,
        IFNULL(SUM(pending_amount),0) total_pending
        FROM customer_sales
        """
    else:
        q = f"""
        SELECT
        IFNULL(SUM(gross_sales),0) total_sales,
        IFNULL(SUM(received_amount),0) total_received,
        IFNULL(SUM(pending_amount),0) total_pending
        FROM customer_sales
        WHERE branch_id={branch_id}
        """

    df = pd.read_sql(q, conn)

    ts = float(df.iloc[0]["total_sales"])
    tr = float(df.iloc[0]["total_received"])
    tp = float(df.iloc[0]["total_pending"])

    percent = (tp / ts * 100) if ts else 0

    c1,c2,c3,c4 = st.columns(4)

    c1.metric("Total Sales", f"₹{ts:,.0f}")
    c2.metric("Received", f"₹{tr:,.0f}")
    c3.metric("Pending", f"₹{tp:,.0f}")
    c4.metric("Pending %", f"{percent:.2f}%")

elif page == "Add Sales":

    st.title("Add Sales")

    branches = pd.read_sql(
        "SELECT branch_id,branch_name FROM branches",
        conn
    )

    if role == "Super Admin":
        branch = st.selectbox(
            "Branch",
            branches["branch_name"]
        )

        selected_branch = int(
            branches[branches["branch_name"] == branch]["branch_id"].iloc[0]
        )
    else:
        selected_branch = branch_id
        st.info("Sales limited to your branch")

    sale_date = st.date_input("Sale Date")
    customer_name = st.text_input("Customer Name")
    mobile = st.text_input("Mobile Number")
    product = st.selectbox("Product", ["DS","DA","BA","FSD"])
    gross = st.number_input("Gross Sales", min_value=0.0)

    if st.button("Save Sale"):
        cur = conn.cursor()

        cur.execute("""
        INSERT INTO customer_sales
        (branch_id,sale_date,customer_name,mobile_number,product_name,gross_sales)
        VALUES(%s,%s,%s,%s,%s,%s)
        """,
        (selected_branch,sale_date,customer_name,mobile,product,gross))

        conn.commit()
        st.success("Sale Added")

elif page == "Add Payment Split":

    st.title("Add Payment Split")

    if role == "Super Admin":
        q = "SELECT sale_id FROM customer_sales"
    else:
        q = f"SELECT sale_id FROM customer_sales WHERE branch_id={branch_id}"

    sales = pd.read_sql(q, conn)

    sale_id = st.selectbox("Sale ID", sales["sale_id"])

    payment_date = st.date_input("Payment Date")
    amount_paid = st.number_input("Amount Paid", min_value=0.0)
    method = st.selectbox("Method", ["Cash","UPI","Card"])

    if st.button("Add Payment"):
        cur = conn.cursor()

        cur.execute("""
        INSERT INTO payment_splits
        (sale_id,payment_date,amount_paid,payment_method)
        VALUES(%s,%s,%s,%s)
        """,
        (sale_id,payment_date,amount_paid,method))

        conn.commit()
        st.success("Payment Added")

elif page == "Sales Report":

    st.title("Sales Report")

    branches = pd.read_sql(
        "SELECT branch_name FROM branches",
        conn
    )

    branch_filter = st.selectbox(
        "Filter Branch",
        ["All"] + branches["branch_name"].tolist()
    )

    query = """
    SELECT
    s.sale_id,
    b.branch_name,
    s.customer_name,
    s.product_name,
    s.gross_sales,
    s.received_amount,
    s.pending_amount,
    s.status
    FROM customer_sales s
    JOIN branches b
    ON s.branch_id=b.branch_id
    """

    if branch_filter != "All":
        query += f" WHERE b.branch_name='{branch_filter}'"

    st.dataframe(pd.read_sql(query, conn), use_container_width=True)

elif page == "Pending Payments":

    st.title("Pending Payments")

    st.dataframe(
        pd.read_sql(
            "SELECT * FROM customer_sales WHERE pending_amount > 0",
            conn
        ),
        use_container_width=True
    )

elif page == "Sales Status":

    st.title("Sales Status")

    df = pd.read_sql("""
    SELECT status,COUNT(*) total
    FROM customer_sales
    GROUP BY status
    """, conn)

    st.dataframe(df)
    st.bar_chart(df.set_index("status"))

elif page == "Branch Analytics":

    st.title("Branch Analytics")

    df = pd.read_sql("""
    SELECT
    b.branch_name,
    SUM(c.gross_sales) total_sales
    FROM customer_sales c
    JOIN branches b
    ON c.branch_id=b.branch_id
    GROUP BY b.branch_name
    """, conn)

    st.dataframe(df)
    st.bar_chart(df.set_index("branch_name"))

elif page == "Payment Method Summary":

    st.title("Payment Method Summary")

    df = pd.read_sql("""
    SELECT
    payment_method,
    SUM(amount_paid) total_collection
    FROM payment_splits
    GROUP BY payment_method
    """, conn)

    st.dataframe(df)
    st.bar_chart(df.set_index("payment_method"))

elif page == "Monthly Trends":

    st.title("Monthly Sales Trends")

    df = pd.read_sql("""
    SELECT
    DATE_FORMAT(sale_date,'%Y-%m') month,
    SUM(gross_sales) total_sales
    FROM customer_sales
    GROUP BY month
    ORDER BY month
    """, conn)

    st.line_chart(df.set_index("month"))

elif page == "SQL Analytics":

    st.title("SQL Analytics")

    queries = {
        "All Sales":"SELECT * FROM customer_sales",
        "Open Sales":"SELECT * FROM customer_sales WHERE status='Open'",
        "Total Gross Sales":"SELECT SUM(gross_sales) total_sales FROM customer_sales",
        "Total Pending":"SELECT SUM(pending_amount) total_pending FROM customer_sales",
        "Top 3 Sales":"SELECT * FROM customer_sales ORDER BY gross_sales DESC LIMIT 3",
        "Payment Method Summary":"SELECT payment_method,SUM(amount_paid) total FROM payment_splits GROUP BY payment_method"
    }

    selected = st.selectbox(
        "Choose Query",
        list(queries.keys())
    )

    st.dataframe(
        pd.read_sql(
            queries[selected],
            conn
        )
    )


queries = {

"1. All Customer Sales":
"SELECT * FROM customer_sales",

"2. All Branches":
"SELECT * FROM branches",

"3. All Payment Splits":
"SELECT * FROM payment_splits",

"4. Open Sales":
"SELECT * FROM customer_sales WHERE status='Open'",

"5. Chennai Branch Sales":
'''
SELECT *
FROM customer_sales cs
JOIN branches b ON cs.branch_id=b.branch_id
WHERE b.branch_name='Chennai'
''',

"6. Total Gross Sales":
"SELECT SUM(gross_sales) AS total_gross_sales FROM customer_sales",

"7. Total Received Amount":
"SELECT SUM(received_amount) AS total_received FROM customer_sales",

"8. Total Pending Amount":
"SELECT SUM(pending_amount) AS total_pending FROM customer_sales",

"9. Sales Count Per Branch":
'''
SELECT b.branch_name, COUNT(*) total_sales
FROM customer_sales cs
JOIN branches b ON cs.branch_id=b.branch_id
GROUP BY b.branch_name
''',

"10. Average Gross Sales":
"SELECT AVG(gross_sales) AS avg_sales FROM customer_sales",

"11. Sales With Branch Name":
'''
SELECT cs.*, b.branch_name
FROM customer_sales cs
JOIN branches b ON cs.branch_id=b.branch_id
''',

"12. Sales With Total Payment Received":
'''
SELECT cs.sale_id,
       cs.customer_name,
       SUM(ps.amount_paid) total_received
FROM customer_sales cs
LEFT JOIN payment_splits ps
ON cs.sale_id=ps.sale_id
GROUP BY cs.sale_id, cs.customer_name
''',

"13. Branch Wise Gross Sales":
'''
SELECT b.branch_name,
       SUM(cs.gross_sales) total_sales
FROM customer_sales cs
JOIN branches b
ON cs.branch_id=b.branch_id
GROUP BY b.branch_name
''',

"14. Sales With Payment Method":
'''
SELECT cs.sale_id,
       cs.customer_name,
       ps.payment_method
FROM customer_sales cs
JOIN payment_splits ps
ON cs.sale_id=ps.sale_id
''',

"15. Sales With Branch Admin":
'''
SELECT cs.sale_id,
       cs.customer_name,
       b.branch_admin_name
FROM customer_sales cs
JOIN branches b
ON cs.branch_id=b.branch_id
''',

"16. Pending Amount Greater Than 5000":
'''
SELECT *
FROM customer_sales
WHERE pending_amount > 5000
''',

"17. Top 3 Highest Sales":
'''
SELECT *
FROM customer_sales
ORDER BY gross_sales DESC
LIMIT 3
''',

"18. Highest Gross Sales Branch":
'''
SELECT b.branch_name,
       SUM(cs.gross_sales) total_sales
FROM customer_sales cs
JOIN branches b
ON cs.branch_id=b.branch_id
GROUP BY b.branch_name
ORDER BY total_sales DESC
LIMIT 1
''',

"19. Monthly Sales Summary":
'''
SELECT YEAR(sale_date) year,
       MONTH(sale_date) month,
       SUM(gross_sales) total_sales
FROM customer_sales
GROUP BY YEAR(sale_date), MONTH(sale_date)
ORDER BY year, month
''',

"20. Payment Method Wise Collection":
'''
SELECT payment_method,
       SUM(amount_paid) total_collection
FROM payment_splits
GROUP BY payment_method
'''
}

conn.close()
