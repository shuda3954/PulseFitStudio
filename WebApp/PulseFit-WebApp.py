import streamlit as st
import pandas as pd
import plotly.express as px
import database as db

db.create_tables()

# PAGE CONFIGURATION
st.set_page_config(
    page_title="PulseFit Studio",
    page_icon="✦",
    layout="wide"
)

# CUSTOM CSS
st.markdown("""
<style>
.stApp {
    background-color: #101014;
    color: #FFFFFF;
}

[data-testid="stSidebar"] {
    background-color: #1B151B;
}

h1, h2, h3 {
    color: #F5EAF0;
}

[data-testid="stMetric"] {
    background-color: #211A21;
    padding: 20px;
    border-radius: 12px;
    border: 1px solid #542638;
}

.stButton button {
    background-color: #8F2948;
    color: white;
    border-radius: 8px;
    border: none;
}
</style>
""", unsafe_allow_html=True)

# LOGIN
db.add_user("admin", "admin123", "admin")

if "role" not in st.session_state:
    st.session_state.role = None
    st.session_state.username = ""

if st.session_state.role is None:

    st.title("✦ PulseFit Studio")
    st.subheader("Studio Administrator Login")

    with st.form("login_form"):

        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        login = st.form_submit_button("Login")

        if login:
            role = db.check_login(username, password)
            if role == "admin":
                st.session_state.role = role
                st.session_state.username = username
                st.rerun()
            else:
                st.error("Invalid username or password.")

    st.stop()

# SIDEBAR
st.sidebar.title("✦ PULSEFIT")
st.sidebar.caption("STUDIO MANAGEMENT")

page = st.sidebar.radio(
    "NAVIGATION",
    [
        "Dashboard",
        "Classes",
        "Members",
        "Bookings",
        "Payments",
        "Equipment"
    ]
)

# DASHBOARD
if page == "Dashboard":

    st.title("Welcome to PulseFit Studio")
    st.caption("Your fitness studio at a glance.")

    paid, pending = db.get_payment_totals()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Members", db.count_rows("members"))
    col2.metric("Classes", db.count_rows("classes"))
    col3.metric("Bookings", db.count_rows("bookings"))
    col4.metric("Revenue", f"RM {paid:.2f}")

    st.divider()

    st.subheader("Payment Overview")

    if paid == 0 and pending == 0:
        st.info("No payments recorded yet.")
    else:
        payment_data = pd.DataFrame({
            "Status": ["Paid", "Pending"],
            "Amount": [paid, pending]
        })

        fig = px.pie(
            payment_data,
            names="Status",
            values="Amount",
            hole=0.6,
            color="Status",
            color_discrete_map={
                "Paid": "#A94363",
                "Pending": "#D29DAF"
            }
        )

        fig.update_layout(
            paper_bgcolor="#101014",
            font_color="white"
        )

        st.plotly_chart(fig, width="stretch")

    st.subheader("Studio Overview")

    availability = db.get_class_availability()

    if availability.empty:
        st.info("Add a class to see the studio overview.")
    else:
        bookings = db.get_bookings()
        waitlisted = len(bookings[bookings["booking_status"] == "waitlisted"])

        top = availability.sort_values("booked", ascending=False).iloc[0]

        left, right = st.columns(2)

        if top["booked"] > 0:
            left.metric("Most Popular Class", top["class_name"])
            left.caption(f"{top['class_instructor']} - {top['booked']} confirmed bookings")
        else:
            left.metric("Most Popular Class", "None yet")

        right.metric("On Waitlist", waitlisted)

        st.subheader("Class Availability")
        st.dataframe(availability, width="stretch")

# CLASSES
elif page == "Classes":

    st.title("Class Management")
    st.subheader("Add a New Class")

    with st.form("class_form"):

        name = st.text_input("Class Name")
        instructor = st.text_input("Instructor")
        date = st.date_input("Date")
        time = st.time_input("Time")
        capacity = st.number_input("Capacity", min_value=1, value=15)

        submitted = st.form_submit_button("Add Class")

        if submitted:
            if name and instructor:
                db.add_class(name, instructor, str(date), time.strftime("%H:%M"), capacity)
                st.success(f"{name} added successfully!")
            else:
                st.error("Please complete all fields.")

    st.subheader("All Classes")
    st.dataframe(db.get_classes(), width="stretch")

# MEMBERS
elif page == "Members":

    st.title("Member Management")
    st.subheader("Add a New Member")

    with st.form("member_form"):

        name = st.text_input("Full Name")
        phone = st.text_input("Phone")
        email = st.text_input("Email")
        join_date = st.date_input("Join Date")
        plan = st.selectbox("Plan", ["Monthly", "Pay-per-class"])
        status = st.selectbox("Status", ["Active", "Expired"])

        submitted = st.form_submit_button("Add Member")

        if submitted:
            if name and phone and email:
                db.add_member(name, phone, email, str(join_date), plan, status)
                st.success(f"{name} added successfully!")
            else:
                st.error("Please complete all fields.")

    st.subheader("All Members")
    st.dataframe(db.get_members(), width="stretch")

# BOOKINGS
elif page == "Bookings":

    st.title("Bookings & Waitlists")
    st.subheader("Make a Booking")

    members = db.get_members()
    classes = db.get_classes()

    if members.empty or classes.empty:
        st.warning("Add at least one member and one class first.")
    else:
        member_options = {}
        for row in members.itertuples():
            member_options[f"{row.member_name} (ID {row.member_id})"] = row.member_id

        class_options = {}
        for row in classes.itertuples():
            class_options[f"{row.class_name} - {row.class_date} {row.class_time} (ID {row.class_id})"] = row.class_id

        with st.form("booking_form"):

            member_choice = st.selectbox("Member", list(member_options.keys()))
            class_choice = st.selectbox("Class", list(class_options.keys()))
            booking_date = st.date_input("Booking Date")

            submitted = st.form_submit_button("Book Class")

            if submitted:
                result = db.add_booking(
                    int(member_options[member_choice]),
                    int(class_options[class_choice]),
                    str(booking_date)
                )
                if result == "confirmed":
                    st.success("Booking confirmed!")
                elif result == "waitlisted":
                    st.warning("Class is full. Member added to the waitlist.")
                else:
                    st.error("This member already booked this class.")

    bookings = db.get_bookings()

    st.subheader("All Bookings")
    st.dataframe(bookings, width="stretch")

    st.subheader("Waitlist")
    st.dataframe(bookings[bookings["booking_status"] == "waitlisted"], width="stretch")

# PAYMENTS
elif page == "Payments":

    st.title("Payment Management")
    st.subheader("Record a Payment")

    choices = db.get_booking_choices()

    if choices.empty:
        st.warning("Make a booking first.")
    else:
        options = {}
        for row in choices.itertuples():
            options[f"Booking {row.booking_id} - {row.member_name} - {row.class_name}"] = (row.member_id, row.booking_id)

        with st.form("payment_form"):

            choice = st.selectbox("Booking", list(options.keys()))
            amount = st.number_input("Amount (RM)", min_value=0.0, value=25.0, step=1.0)
            payment_date = st.date_input("Payment Date")
            status = st.selectbox("Status", ["paid", "pending"])

            submitted = st.form_submit_button("Record Payment")

            if submitted:
                member_id, booking_id = options[choice]
                db.add_payment(int(member_id), int(booking_id), float(amount), str(payment_date), status)
                st.success("Payment recorded!")

    st.subheader("All Payments")
    st.dataframe(db.get_payments(), width="stretch")

# EQUIPMENT
elif page == "Equipment":

    st.title("Equipment Management")
    st.subheader("Add Equipment")

    with st.form("equipment_form"):

        name = st.text_input("Equipment Name")
        status = st.selectbox("Status", ["Good", "Needs Repair", "Under Maintenance"])
        last_service = st.date_input("Last Service Date")
        notes = st.text_input("Notes")

        submitted = st.form_submit_button("Add Equipment")

        if submitted:
            if name and notes:
                db.add_equipment(name, status, str(last_service), notes)
                st.success(f"{name} added successfully!")
            else:
                st.error("Please complete all fields.")

    st.subheader("All Equipment")
    st.dataframe(db.get_equipment(), width="stretch")
    
