import streamlit as st
import pandas as pd
from datetime import date
import database

st.set_page_config(page_title="FreshTrack", page_icon="🥬")

database.create_table()

st.title("🥬 FreshTrack")
st.write("Smart Food Waste Prediction System")

# -------------------- LOGIN / SIGN UP --------------------

if "user_id" not in st.session_state:
    st.session_state.user_id = None

if "username" not in st.session_state:
    st.session_state.username = None

if st.session_state.user_id is None:
    st.subheader("Welcome to FreshTrack")
    st.write("Create an account or log in to see your own grocery list.")

    login_tab, signup_tab = st.tabs(["Log In", "Create Account"])

    with login_tab:
        with st.form("login_form"):
            login_username = st.text_input("Username", key="login_username")
            login_password = st.text_input(
                "Password", type="password", key="login_password"
            )
            login_submit = st.form_submit_button("Log In")

        if login_submit:
            user_id = database.authenticate_user(
                login_username, login_password
            )

            if user_id is not None:
                database.claim_unassigned_items(user_id)
                st.session_state.user_id = user_id
                st.session_state.username = database.get_username(user_id)
                st.success("Logged in successfully!")
                st.rerun()
            else:
                st.error("Incorrect username or password.")

    with signup_tab:
        with st.form("signup_form"):
            new_username = st.text_input("Choose a username", key="new_username")
            new_password = st.text_input(
                "Choose a password", type="password", key="new_password"
            )
            confirm_password = st.text_input(
                "Confirm password", type="password", key="confirm_password"
            )
            signup_submit = st.form_submit_button("Create Account")

        if signup_submit:
            if new_password != confirm_password:
                st.error("The passwords do not match.")
            else:
                success, message, user_id = database.register_user(
                    new_username, new_password
                )

                if success:
                    database.claim_unassigned_items(user_id)
                    st.session_state.user_id = user_id
                    st.session_state.username = database.get_username(user_id)
                    st.success(message)
                    st.rerun()
                else:
                    st.error(message)

    st.info(
        "Your grocery records are separated by account. "
        "Use your own username whenever you return."
    )
    st.stop()


# -------------------- LOGGED-IN USER --------------------

user_id = st.session_state.user_id

st.sidebar.write(f"Logged in as **{st.session_state.username}**")
if st.sidebar.button("Log Out"):
    st.session_state.user_id = None
    st.session_state.username = None
    st.rerun()

menu = st.sidebar.selectbox(
    "Choose Option",
    [
        "Dashboard",
        "Add Grocery",
        "View Inventory",
        "Update Grocery",
        "Delete Grocery",
        "Track Consumption"
    ]
)

if menu == "Add Grocery":
    st.header("Add New Grocery")

    with st.form("grocery_form"):
        name = st.text_input("Food Name")
        quantity = st.number_input("Quantity", min_value=0.1, value=1.0)
        unit = st.selectbox(
            "Unit", ["kg", "grams", "litres", "pieces", "packets"]
        )
        purchase_date = st.date_input("Purchase Date", value=date.today())
        expiry_date = st.date_input("Expiry Date", value=date.today())
        submit = st.form_submit_button("Add Item")

    if submit:
        if not name.strip():
            st.error("Please enter a food name.")
        elif expiry_date < purchase_date:
            st.error("Expiry date cannot be before purchase date.")
        else:
            database.add_item(
                user_id,
                name.strip(),
                quantity,
                unit,
                str(purchase_date),
                str(expiry_date)
            )
            st.success("Grocery added successfully!")
            st.rerun()


elif menu == "View Inventory":
    st.header("Grocery Inventory")
    items = database.view_items(user_id)

    if items:
        df = pd.DataFrame(
            items,
            columns=[
                "ID", "Name", "Quantity", "Unit",
                "Purchase Date", "Expiry Date", "Status"
            ]
        )

        df["Expiry Date"] = pd.to_datetime(df["Expiry Date"])
        today = pd.Timestamp(date.today())
        df["Days Remaining"] = (df["Expiry Date"] - today).dt.days

        def get_alert(days):
            if days < 0:
                return "Expired"
            elif days == 0:
                return "Expires Today"
            elif days <= 3:
                return "Expiring Soon"
            return "Safe"

        df["Expiry Alert"] = df["Days Remaining"].apply(get_alert)

        st.subheader("Expiry Summary")
        col1, col2, col3 = st.columns(3)
        col1.metric("Expired Items", len(df[df["Days Remaining"] < 0]))
        col2.metric(
            "Expiring Soon",
            len(df[
                (df["Days Remaining"] >= 0) &
                (df["Days Remaining"] <= 3)
            ])
        )
        col3.metric("Safe Items", len(df[df["Days Remaining"] > 3]))

        st.subheader("Your Grocery Inventory")
        st.dataframe(df, use_container_width=True, hide_index=True)

        expiring = df[df["Days Remaining"] <= 3]
        if not expiring.empty:
            st.warning("Some groceries need your attention!")
            for _, item in expiring.iterrows():
                if item["Days Remaining"] < 0:
                    st.error(
                        f'{item["Name"]} has passed its listed expiry date.'
                    )
                elif item["Days Remaining"] == 0:
                    st.warning(
                        f'{item["Name"]} is at its listed expiry date today.'
                    )
                else:
                    st.info(
                        f'{item["Name"]} expires in {item["Days Remaining"]} days.'
                    )
    else:
        st.info("No groceries added yet.")


elif menu == "Update Grocery":
    st.header("✏️ Update Grocery")
    items = database.view_items(user_id)

    if items:
        item_ids = [item[0] for item in items]
        selected_id = st.selectbox("Select Grocery ID", item_ids)
        selected = next(item for item in items if item[0] == selected_id)

        with st.form("update_form"):
            name = st.text_input("Food Name", value=selected[1])
            quantity = st.number_input(
                "Quantity", min_value=0.1, value=float(selected[2])
            )
            units = ["kg", "grams", "litres", "pieces", "packets"]
            unit = st.selectbox(
                "Unit", units, index=units.index(selected[3])
            )
            purchase = st.date_input(
                "Purchase Date", value=date.fromisoformat(selected[4])
            )
            expiry = st.date_input(
                "Expiry Date", value=date.fromisoformat(selected[5])
            )
            submit = st.form_submit_button("Update Item")

        if submit:
            if not name.strip():
                st.error("Enter a food name.")
            elif expiry < purchase:
                st.error("Expiry date cannot be before purchase date.")
            else:
                database.update_item(
                    user_id,
                    selected_id,
                    name.strip(),
                    quantity,
                    unit,
                    str(purchase),
                    str(expiry)
                )
                st.success("Grocery updated successfully!")
                st.rerun()
    else:
        st.info("No groceries available to update.")


elif menu == "Delete Grocery":
    st.header("🗑️ Delete Grocery")
    items = database.view_items(user_id)

    if items:
        item_ids = [item[0] for item in items]
        selected_id = st.selectbox("Select Grocery ID", item_ids)
        selected = next(item for item in items if item[0] == selected_id)

        st.write("Selected Food:", selected[1])
        st.write("Quantity:", selected[2], selected[3])
        confirm = st.checkbox(
            "I confirm that I want to delete this grocery."
        )

        if st.button("Delete Item"):
            if confirm:
                database.delete_item(user_id, selected_id)
                st.success("Grocery deleted successfully!")
                st.rerun()
            else:
                st.warning("Please confirm before deleting.")
    else:
        st.info("No groceries available to delete.")


elif menu == "Track Consumption":
    st.header("🍎 Food Consumption Tracking")
    items = database.view_items(user_id)

    available_items = [
        item for item in items if item[6] == "Available"
    ]

    if available_items:
        item_ids = [item[0] for item in available_items]
        selected_id = st.selectbox(
            "Select Food Item",
            item_ids,
            format_func=lambda item_id: next(
                item[1] for item in available_items if item[0] == item_id
            )
        )
        status = st.selectbox(
            "Update Food Status", ["Consumed", "Wasted"]
        )

        if st.button("Save Status"):
            database.update_status(user_id, selected_id, status)
            st.success("Food status updated successfully!")
            st.rerun()
    else:
        st.info("No available groceries to track.")

    st.subheader("Consumption History")
    if items:
        consumed = [item for item in items if item[6] == "Consumed"]
        wasted = [item for item in items if item[6] == "Wasted"]

        col1, col2 = st.columns(2)
        col1.metric("Consumed Items", len(consumed))
        col2.metric("Wasted Items", len(wasted))

        st.write("**Consumed Food**")
        for item in consumed:
            st.write(f"✅ {item[1]}")

        st.write("**Wasted Food**")
        for item in wasted:
            st.write(f"⚠️ {item[1]}")


elif menu == "Dashboard":
    st.header("📊 FreshTrack Dashboard")
    items = database.view_items(user_id)

    total = len(items)
    available = sum(1 for item in items if item[6] == "Available")
    consumed = sum(1 for item in items if item[6] == "Consumed")
    wasted = sum(1 for item in items if item[6] == "Wasted")
    expired = sum(
        1 for item in items
        if item[5] < str(date.today()) and item[6] == "Available"
    )

    col1, col2, col3 = st.columns(3)
    col1.metric("Total Groceries", total)
    col2.metric("Available", available)
    col3.metric("Consumed", consumed)

    col4, col5, col6 = st.columns(3)
    col4.metric("Wasted", wasted)
    col5.metric("Expired", expired)

    waste_percentage = (
        (wasted / (consumed + wasted)) * 100
        if consumed + wasted > 0 else 0
    )
    col6.metric("Waste Percentage", f"{waste_percentage:.1f}%")

    st.subheader("Food Status Overview")
    if total > 0:
        chart_data = pd.DataFrame({
            "Status": ["Available", "Consumed", "Wasted"],
            "Count": [available, consumed, wasted]
        })
        st.bar_chart(chart_data.set_index("Status"))
    else:
        st.info("Add groceries to see your dashboard.")
