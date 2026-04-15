import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
import numpy as np
import os

# ---------- LOAD USERS ----------
def load_users():
    if os.path.exists("users.csv"):
        return pd.read_csv("users.csv")
    else:
        return pd.DataFrame(columns=["username", "password"])

def save_user(username, password):
    df = load_users()
    username = username.strip()
    password = password.strip()

    new_user = pd.DataFrame([[username, password]], columns=["username", "password"])
    df = pd.concat([df, new_user], ignore_index=True)
    df.to_csv("users.csv", index=False)

# ---------- SESSION ----------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

# ---------- LOGIN / REGISTER ----------
if not st.session_state.logged_in:
    st.title("🔐 Login / Register")

    choice = st.radio("Select Option", ["Login", "Register"])

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    # REGISTER
    if choice == "Register":
        if st.button("Register"):
            users = load_users()
            username_clean = username.strip()

            if username_clean in users["username"].astype(str).str.strip().values:
                st.error("User already exists")
            else:
                save_user(username, password)
                st.success("Registered successfully! Now login.")

    # LOGIN
    if choice == "Login":
        if st.button("Login"):
            users = load_users()

            username_input = username.strip()
            password_input = password.strip()

            users["username"] = users["username"].astype(str).str.strip()
            users["password"] = users["password"].astype(str).str.strip()

            user = users[
                (users["username"] == username_input) &
                (users["password"] == password_input)
            ]

            if not user.empty:
                st.session_state.logged_in = True
                st.success("Login successful!")
                st.rerun()
            else:
                st.error("Invalid credentials")

# ---------- MAIN APP ----------
else:
    st.set_page_config(page_title="Ultimate Finance Dashboard", layout="wide")

    st.title("💸 Ultimate Finance Dashboard")

    # Logout
    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.rerun()

    # Upload file
    uploaded_file = st.file_uploader("Upload CSV", type=["csv"])

    if uploaded_file:
        data = pd.read_csv(uploaded_file)
        data['Date'] = pd.to_datetime(data['Date'])

        # ---------- SIDEBAR FILTERS ----------
        st.sidebar.header("Filters")

        categories = st.sidebar.multiselect(
            "Category",
            data['Category'].unique(),
            default=data['Category'].unique()
        )

        filtered = data[data['Category'].isin(categories)]

        # Date filter
        date_range = st.sidebar.date_input(
            "Select Date Range",
            [data['Date'].min(), data['Date'].max()]
        )

        filtered = filtered[
            (filtered['Date'] >= pd.to_datetime(date_range[0])) &
            (filtered['Date'] <= pd.to_datetime(date_range[1]))
        ]

        # ---------- TABS ----------
        tab1, tab2, tab3 = st.tabs(["📊 Dashboard", "🧠 Insights", "🤖 Prediction"])

        # ---------- DASHBOARD ----------
        with tab1:
            col1, col2, col3 = st.columns(3)

            col1.metric("💰 Total", f"₹{filtered['Amount'].sum()}")
            col2.metric("📊 Average", f"₹{round(filtered['Amount'].mean(),2)}")
            col3.metric("📅 Entries", len(filtered))

            st.subheader("📄 Data Preview")
            st.dataframe(filtered)

            # TOP 5 EXPENSES
            st.subheader("🔥 Top 5 Highest Expenses")
            top5 = filtered.sort_values(by='Amount', ascending=False).head(5)
            st.dataframe(top5)

            st.subheader("📊 Category Analysis")
            st.bar_chart(filtered.groupby('Category')['Amount'].sum())

            st.subheader("📈 Daily Trend")
            st.line_chart(filtered.set_index('Date')['Amount'])

            # Monthly analysis
            st.subheader("📅 Monthly Spending")
            filtered['Month'] = filtered['Date'].dt.to_period('M')
            monthly = filtered.groupby('Month')['Amount'].sum()
            st.line_chart(monthly)

            # Comparison
            if len(monthly) > 1:
                change = monthly.iloc[-1] - monthly.iloc[-2]

                if change > 0:
                    st.error(f"📈 Spending increased by ₹{change}")
                else:
                    st.success(f"📉 Spending decreased by ₹{abs(change)}")

        # ---------- INSIGHTS ----------
        with tab2:
            st.subheader("🧠 Smart Insights")

            cat = filtered.groupby('Category')['Amount'].sum()

            if len(cat) > 0:
                st.success(f"💡 Highest spending category: {cat.idxmax()} (₹{cat.max()})")

                st.info(f"📊 Average spend: ₹{round(filtered['Amount'].mean(),2)}")

                if filtered['Amount'].mean() > 300:
                    st.warning("⚠️ You are spending more than average")

                top_day = filtered.loc[filtered['Amount'].idxmax()]
                st.error(f"🚨 Highest spend ₹{top_day['Amount']} on {top_day['Date'].date()}")

                fig, ax = plt.subplots()
                cat.plot(kind='pie', autopct='%1.1f%%', ax=ax)
                ax.set_ylabel("")
                st.pyplot(fig)

        # ---------- PREDICTION ----------
        with tab3:
            st.subheader("🤖 Future Prediction")

            if len(filtered) > 2:
                filtered_copy = filtered.copy()
                filtered_copy['Day'] = range(1, len(filtered_copy)+1)

                model = LinearRegression()
                model.fit(filtered_copy[['Day']], filtered_copy['Amount'])

                future = np.array(range(1, len(filtered_copy)+10)).reshape(-1,1)
                pred = model.predict(future)

                st.line_chart(pred)

        # ---------- DOWNLOAD ----------
        csv = filtered.to_csv(index=False).encode('utf-8')

        st.download_button(
            "📥 Download Report",
            csv,
            "finance_report.csv",
            "text/csv"
        )