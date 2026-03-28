import streamlit as st
import mysql.connector
import pandas as pd
import plotly.express as px
import requests

# -------------------------------
# MySQL Connection
# -------------------------------
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="root",
    database="phonepe_data"
)

# -------------------------------
# Streamlit Page Setup
# -------------------------------
st.set_page_config(page_title="PhonePe Transaction Insights", layout="wide")
st.title("PhonePe Transaction Insights")

# -------------------------------
# Default Values
# -------------------------------
selected_state = "Maharashtra"
selected_year = 2024
selected_quarter = 4
geojson_url = "https://gist.githubusercontent.com/jbrobst/56c13bbbf9d97d187fea01ca62ea5112/raw/e388c4cae20aa53cb5090210a42ebb9b765c0a36/india_states.geojson"

# -------------------------------
# Helper Functions
# -------------------------------
def run_query(query, params=None):
    return pd.read_sql(query, conn, params=params)


def plot_if_not_empty(df, fig_builder, empty_message="No data available for this visualization."):
    if df is not None and not df.empty:
        fig = fig_builder(df)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning(empty_message)


def normalize_state_names(df, column_name="States"):
    state_mapping = {
        "Andaman & Nicobar Islands": "Andaman and Nicobar",
        "Dadra & Nagar Haveli & Daman & Diu": "Dadra and Nagar Haveli and Daman and Diu",
        "Jammu & Kashmir": "Jammu and Kashmir",
        "NCT of Delhi": "Delhi",
        "Odisha": "Odisha",
        "Puducherry": "Puducherry"
    }
    if column_name in df.columns:
        df[column_name] = df[column_name].replace(state_mapping)
    return df


# -------------------------------
# Sidebar Navigation
# -------------------------------
page = st.sidebar.selectbox("Navigation", ["Home", "Analysis"])

# -------------------------------
# Home Page
# -------------------------------
if page == "Home":
    st.subheader("Overall Analysis of PhonePe Dataset")

    kpi_query = """
    SELECT 
        SUM(Transaction_Amount) AS Total_Amount,
        SUM(Transaction_Count) AS Total_Count
    FROM Aggregated_Transaction
    """

    user_kpi_query = """
    SELECT
        SUM(Registered_Users) AS Total_Users,
        SUM(App_Opens) AS Total_App_Opens
    FROM Aggregated_User
    """

    map_query = """
    SELECT States,
           SUM(Transaction_Amount) AS Total_Amount
    FROM Aggregated_Transaction
    GROUP BY States
    ORDER BY Total_Amount DESC
    """

    kpi_df = run_query(kpi_query)
    user_kpi_df = run_query(user_kpi_query)
    map_df = run_query(map_query)
    map_df = normalize_state_names(map_df, "States")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(
            "Total Transaction Amount",
            f"{float(kpi_df['Total_Amount'].fillna(0).iloc[0]):,.0f}"
        )
    with col2:
        st.metric(
            "Total Transaction Count",
            f"{int(kpi_df['Total_Count'].fillna(0).iloc[0]):,}"
        )
    with col3:
        st.metric(
            "Total Registered Users",
            f"{int(user_kpi_df['Total_Users'].fillna(0).iloc[0]):,}"
        )
    with col4:
        st.metric(
            "Total App Opens",
            f"{int(user_kpi_df['Total_App_Opens'].fillna(0).iloc[0]):,}"
        )

    st.markdown("---")
    st.markdown("### India State-Level Transaction Map")

    try:
        india_geojson = requests.get(geojson_url, timeout=20).json()

        if not map_df.empty:
            fig_map = px.choropleth(
                map_df,
                geojson=india_geojson,
                featureidkey="properties.ST_NM",
                locations="States",
                color="Total_Amount",
                color_continuous_scale="Viridis",
                title="Overall Transaction Amount Across Indian States",
                hover_name="States",
                hover_data={"Total_Amount": ":,.0f"}
            )
            fig_map.update_geos(fitbounds="locations", visible=False)
            fig_map.update_layout(
                margin={"r": 0, "t": 50, "l": 0, "b": 0},
                coloraxis_colorbar_title="Amount"
            )
            st.plotly_chart(fig_map, use_container_width=True)
        else:
            st.warning("No state-level transaction data available for the map.")
    except Exception as e:
        st.error(f"Unable to load map visualization: {e}")

# -------------------------------
# Analysis Page
# -------------------------------
elif page == "Analysis":
    case = st.selectbox(
        "Select Business Case Study",
        [
            "Decoding Transaction Dynamics on PhonePe",
            "Transaction Analysis Across States and Districts",
            "User Registration Analysis",
            "Transaction Analysis for Market Expansion",
            "User Engagement and Growth Strategy"
        ]
    )

    # 1. Decoding Transaction Dynamics on PhonePe
    if case == "Decoding Transaction Dynamics on PhonePe":
        st.header("Decoding Transaction Dynamics on PhonePe")

        state_query = "SELECT DISTINCT States FROM Aggregated_Transaction ORDER BY States"
        state_list = run_query(state_query)["States"].dropna().tolist()
        default_index = state_list.index(selected_state) if selected_state in state_list else 0
        selected_state = st.selectbox("Choose State", state_list, index=default_index)

        col1, col2 = st.columns(2)

        query1 = """
        SELECT Transaction_Type,
               SUM(Transaction_Amount) AS Total_Amount
        FROM Aggregated_Transaction
        WHERE Year = %s AND States = %s AND Quarter = %s
        GROUP BY Transaction_Type
        ORDER BY Total_Amount DESC
        """
        df1 = run_query(query1, (selected_year, selected_state, selected_quarter))

        with col1:
            plot_if_not_empty(
                df1,
                lambda d: px.bar(
                    d,
                    x="Transaction_Type",
                    y="Total_Amount",
                    color="Transaction_Type",
                    title="Transaction Amount by Type"
                ),
                "No transaction type data available."
            )

        query2 = """
        SELECT Quarter,
               SUM(Transaction_Count) AS Total_Count,
               SUM(Transaction_Amount) AS Total_Amount
        FROM Aggregated_Transaction
        WHERE Year = %s AND States = %s
        GROUP BY Quarter
        ORDER BY Quarter
        """
        df2 = run_query(query2, (selected_year, selected_state))

        with col2:
            plot_if_not_empty(
                df2,
                lambda d: px.line(
                    d,
                    x="Quarter",
                    y="Total_Amount",
                    markers=True,
                    title="Quarter-wise Transaction Amount"
                ),
                "No quarter-wise transaction amount data available."
            )

        col3, col4 = st.columns(2)

        query3 = """
        SELECT Year,
               SUM(Transaction_Count) AS Total_Count
        FROM Aggregated_Transaction
        WHERE States = %s AND Year >= 2020
        GROUP BY Year
        ORDER BY Year
        """
        df3 = run_query(query3, (selected_state,))

        with col3:
            plot_if_not_empty(
                df3,
                lambda d: px.line(
                    d,
                    x="Year",
                    y="Total_Count",
                    markers=True,
                    title="Transaction Count Over Years"
                ),
                "No yearly transaction count data available."
            )

        query4 = """
        SELECT Year,
               Total_Amount,
               LAG(Total_Amount) OVER (ORDER BY Year) AS Prev_Year_Amount,
               ROUND(
                   (
                       (Total_Amount - LAG(Total_Amount) OVER (ORDER BY Year))
                       / NULLIF(LAG(Total_Amount) OVER (ORDER BY Year), 0)
                   ) * 100,
                   2
               ) AS Growth_Percentage
        FROM (
            SELECT Year,
                   SUM(Transaction_Amount) AS Total_Amount
            FROM Aggregated_Transaction
            WHERE States = %s
            GROUP BY Year
        ) t
        ORDER BY Year
        """
        df4 = run_query(query4, (selected_state,))

        with col4:
            if not df4.empty:
                df4["Year"] = df4["Year"].astype(str)
                df4["Growth_Percentage"] = pd.to_numeric(
                    df4["Growth_Percentage"], errors="coerce"
                )
                df4 = df4.dropna(subset=["Growth_Percentage"])

                if not df4.empty:
                    fig4 = px.bar(
                        df4,
                        x="Year",
                        y="Growth_Percentage",
                        text="Growth_Percentage",
                        title=f"Year-over-Year Transaction Growth - {selected_state}",
                        color="Growth_Percentage",
                        color_continuous_scale="Tealgrn"
                    )
                    fig4.update_traces(textposition="outside")
                    fig4.update_layout(
                        showlegend=False,
                        xaxis_title="Year",
                        yaxis_title="Growth Percentage (%)",
                        coloraxis_showscale=False
                    )
                    st.plotly_chart(fig4, use_container_width=True)
                else:
                    st.warning(f"No growth data available for {selected_state}.")
            else:
                st.warning(f"No growth data available for {selected_state}.")

        query5 = """
        SELECT Quarter,
               SUM(Transaction_Amount) AS Total_Amount
        FROM Aggregated_Transaction
        WHERE Year = %s AND States = %s
        GROUP BY Quarter
        ORDER BY Total_Amount DESC
        """
        df5 = run_query(query5, (selected_year, selected_state))

        plot_if_not_empty(
            df5,
            lambda d: px.pie(
                d,
                names="Quarter",
                values="Total_Amount",
                title="Quarter Contribution to Transaction Amount"
            ),
            "No quarter contribution data available."
        )

    # 2. Transaction Analysis Across States and Districts
    elif case == "Transaction Analysis Across States and Districts":
        st.header("Transaction Analysis Across States and Districts")

        state_query = "SELECT DISTINCT States FROM Aggregated_Transaction ORDER BY States"
        state_list = run_query(state_query)["States"].dropna().tolist()
        default_index = state_list.index(selected_state) if selected_state in state_list else 0
        selected_state = st.selectbox("Choose State", state_list, index=default_index)

        col1, col2 = st.columns(2)

        query1 = """
        SELECT Districts,
               SUM(Transaction_Amount) AS Total_Amount,
               ROUND(
                   SUM(Transaction_Amount) * 100.0 /
                   NULLIF(
                       (
                           SELECT SUM(Transaction_Amount)
                           FROM Map_Transaction
                           WHERE States = %s
                       ), 0
                   ),
                   2
               ) AS Contribution_Percentage
        FROM Map_Transaction
        WHERE States = %s
        GROUP BY Districts
        ORDER BY Contribution_Percentage DESC
        LIMIT 10
        """
        df1 = run_query(query1, (selected_state, selected_state))

        with col1:
            if not df1.empty:
                df1["Districts"] = df1["Districts"].fillna("Unknown")
                df1["Contribution_Percentage"] = pd.to_numeric(
                    df1["Contribution_Percentage"], errors="coerce"
                )
                df1 = df1.dropna(subset=["Contribution_Percentage"])

                fig1 = px.bar(
                    df1,
                    x="Districts",
                    y="Contribution_Percentage",
                    text="Contribution_Percentage",
                    color="Contribution_Percentage",
                    color_continuous_scale="Tealgrn",
                    title=f"District-wise Contribution Percentage - {selected_state}"
                )

                fig1.update_traces(textposition="outside")
                fig1.update_layout(
                    xaxis_title="Districts",
                    yaxis_title="Contribution Percentage (%)",
                    coloraxis_showscale=False,
                    showlegend=False
                )

                st.plotly_chart(fig1, use_container_width=True)
            else:
                st.warning(f"No district-wise contribution data available for {selected_state}.")

        query2 = """
        SELECT Districts,
               SUM(Transaction_Amount) AS Amount
        FROM Map_Transaction
        WHERE Year = %s AND States = %s
        GROUP BY Districts
        ORDER BY Amount DESC
        """
        df2 = run_query(query2, (selected_year, selected_state))

        with col2:
            plot_if_not_empty(
                df2,
                lambda d: px.bar(
                    d,
                    x="Districts",
                    y="Amount",
                    color="Districts",
                    title="Top Districts by Transaction Amount"
                )
            )

        col3, col4 = st.columns(2)

        query3 = """
        SELECT Districts,
               SUM(Transaction_Count) AS Total_Count
        FROM Map_Transaction
        WHERE Year = %s AND States = %s
        GROUP BY Districts
        ORDER BY Total_Count DESC
        LIMIT 10
        """
        df3 = run_query(query3, (selected_year, selected_state))

        with col3:
            plot_if_not_empty(
                df3,
                lambda d: px.bar(
                    d,
                    x="Districts",
                    y="Total_Count",
                    color="Districts",
                    title="Top Ten Districts by Transaction Count"
                )
            )

        query4 = """
        SELECT States,
               SUM(Transaction_Count) AS Total_Count
        FROM Aggregated_Transaction
        GROUP BY States
        ORDER BY Total_Count DESC
        LIMIT 10
        """
        df4 = run_query(query4)

        with col4:
            plot_if_not_empty(
                df4,
                lambda d: px.bar(
                    d,
                    x="States",
                    y="Total_Count",
                    color="States",
                    title="Top Ten States by Transaction Count"
                )
            )

        query5 = """
        SELECT Quarter,
               SUM(Transaction_Amount) AS Total_Amount
        FROM Aggregated_Transaction
        WHERE States = %s AND Year = %s
        GROUP BY Quarter
        ORDER BY Quarter
        """
        df5 = run_query(query5, (selected_state, selected_year))

        plot_if_not_empty(
            df5,
            lambda d: px.line(
                d,
                x="Quarter",
                y="Total_Amount",
                markers=True,
                title="Quarter-wise State Comparison"
            )
        )

    # 3. User Registration Analysis
    elif case == "User Registration Analysis":
        st.header("User Registration Analysis")

        state_query = "SELECT DISTINCT States FROM Aggregated_Transaction ORDER BY States"
        state_list = run_query(state_query)["States"].dropna().tolist()
        default_index = state_list.index(selected_state) if selected_state in state_list else 0
        selected_state = st.selectbox("Choose State", state_list, index=default_index)

        metric_query = """
        SELECT SUM(Registered_Users) AS Users,
               SUM(App_Opens) AS App_Opens
        FROM Aggregated_User
        WHERE Year = %s AND States = %s
        """
        metric_df = run_query(metric_query, (selected_year, selected_state))

        m1, m2 = st.columns(2)
        with m1:
            st.metric("Registered Users", int(metric_df["Users"].fillna(0).iloc[0]))
        with m2:
            st.metric("App Opens", int(metric_df["App_Opens"].fillna(0).iloc[0]))

        col1, col2 = st.columns(2)

        query1 = """
        SELECT Year,
               SUM(Registered_Users) AS Total_Users
        FROM Aggregated_User
        WHERE States = %s AND Year >= 2020
        GROUP BY Year
        ORDER BY Year
        """
        df1 = run_query(query1, (selected_state,))

        with col1:
            plot_if_not_empty(
                df1,
                lambda d: px.line(
                    d,
                    x="Year",
                    y="Total_Users",
                    markers=True,
                    title="Registered Users Over Years"
                )
            )

        query2 = """
        SELECT Year,
               SUM(App_Opens) AS Total_App_Opens
        FROM Aggregated_User
        WHERE States = %s AND Year >= 2020
        GROUP BY Year
        ORDER BY Year
        """
        df2 = run_query(query2, (selected_state,))

        with col2:
            plot_if_not_empty(
                df2,
                lambda d: px.line(
                    d,
                    x="Year",
                    y="Total_App_Opens",
                    markers=True,
                    title="App Opens Over Years"
                )
            )

        col3, col4 = st.columns(2)

        query3 = """
        SELECT States,
               SUM(Registered_Users) AS Total_Users
        FROM Aggregated_User
        WHERE Year >= 2020
        GROUP BY States
        ORDER BY Total_Users DESC
        LIMIT 10
        """
        df3 = run_query(query3)

        with col3:
            plot_if_not_empty(
                df3,
                lambda d: px.bar(
                    d,
                    x="States",
                    y="Total_Users",
                    color="States",
                    title="Top States by Registered Users"
                )
            )

        query4 = """
        SELECT District AS Districts,
               SUM(Registered_Users) AS Total_Users
        FROM Map_User
        WHERE States = %s AND Year = %s
        GROUP BY District
        ORDER BY Total_Users DESC
        """
        df4 = run_query(query4, (selected_state, selected_year))

        with col4:
            plot_if_not_empty(
                df4,
                lambda d: px.bar(
                    d,
                    x="Districts",
                    y="Total_Users",
                    color="Districts",
                    title="Top Districts by Registered Users"
                )
            )

        query5 = """
        SELECT Year,
               ROUND(SUM(App_Opens) / NULLIF(SUM(Registered_Users), 0), 2) AS Opens_Per_User
        FROM Aggregated_User
        WHERE States = %s AND Year >= 2020
        GROUP BY Year
        ORDER BY Year
        """
        df5 = run_query(query5, (selected_state,))

        plot_if_not_empty(
            df5,
            lambda d: px.line(
                d,
                x="Year",
                y="Opens_Per_User",
                markers=True,
                title="User Engagement Ratio Over Years"
            )
        )

    # 4. Transaction Analysis for Market Expansion
    elif case == "Transaction Analysis for Market Expansion":
        st.header("Transaction Analysis for Market Expansion")

        state_query = "SELECT DISTINCT States FROM Aggregated_Transaction ORDER BY States"
        state_list = run_query(state_query)["States"].dropna().tolist()
        default_index = state_list.index(selected_state) if selected_state in state_list else 0
        selected_state = st.selectbox("Choose State", state_list, index=default_index)

        col1, col2 = st.columns(2)

        query1 = """
        SELECT States,
               SUM(Transaction_Amount) AS Amount
        FROM Aggregated_Transaction
        WHERE Year = %s
        GROUP BY States
        ORDER BY Amount DESC
        LIMIT 10
        """
        df1 = run_query(query1, (selected_year,))

        with col1:
            plot_if_not_empty(
                df1,
                lambda d: px.pie(
                    d,
                    names="States",
                    values="Amount",
                    title="Top Ten Performing States"
                )
            )

        query2 = """
        SELECT States,
               SUM(Registered_Users) AS Users
        FROM Aggregated_User
        WHERE Year = %s
        GROUP BY States
        ORDER BY Users DESC
        LIMIT 10
        """
        df2 = run_query(query2, (selected_year,))

        with col2:
            plot_if_not_empty(
                df2,
                lambda d: px.bar(
                    d,
                    x="States",
                    y="Users",
                    color="States",
                    title="Top Ten States by Registered Users"
                )
            )

        col3, col4 = st.columns(2)

        query3 = """
        SELECT Districts,
               SUM(Transaction_Amount) AS Amount
        FROM Map_Transaction
        WHERE Year = %s AND States = %s
        GROUP BY Districts
        ORDER BY Amount ASC
        LIMIT 10
        """
        df3 = run_query(query3, (selected_year, selected_state))

        with col3:
            plot_if_not_empty(
                df3,
                lambda d: px.bar(
                    d,
                    x="Districts",
                    y="Amount",
                    color="Districts",
                    title="Low Performing Districts by Transaction Amount"
                )
            )

        query4 = """
        SELECT u.District AS Districts,
               SUM(u.Registered_Users) AS Users,
               SUM(t.Transaction_Amount) AS Amount
        FROM Map_User u
        JOIN Map_Transaction t
          ON u.States = t.States
         AND u.District = t.Districts
         AND u.Year = t.Year
        WHERE u.States = %s AND u.Year = %s
        GROUP BY u.District
        ORDER BY Users DESC, Amount ASC
        LIMIT 10
        """
        df4 = run_query(query4, (selected_state, selected_year))

        with col4:
            plot_if_not_empty(
                df4,
                lambda d: px.scatter(
                    d,
                    x="Users",
                    y="Amount",
                    text="Districts",
                    title="High Users but Low Transaction Districts",
                    size="Users",
                    color="Districts",
                    labels={
                        "Users": "Registered Users",
                        "Amount": "Transaction Amount",
                        "Districts": "District"
                    }
                ).update_traces(
                    textposition="top center",
                    marker=dict(size=14, opacity=0.75, line=dict(width=1, color="black"))
                ).update_layout(
                    title={
                        "text": f"High Users but Low Transaction Districts<br><sup>{selected_state}</sup>",
                        "x": 0.5
                    },
                    xaxis_title="Registered Users",
                    yaxis_title="Transaction Amount",
                    showlegend=False
                )
            )

        query5 = """
        SELECT u.States,
               SUM(u.Registered_Users) AS Users,
               SUM(t.Transaction_Amount) AS Amount
        FROM Aggregated_User u
        JOIN Aggregated_Transaction t
          ON u.States = t.States
         AND u.Year = t.Year
        WHERE u.Year >= 2020
        GROUP BY u.States
        ORDER BY Users DESC, Amount ASC
        """
        df5 = run_query(query5)

        plot_if_not_empty(
            df5,
            lambda d: px.scatter(
                d,
                x="Users",
                y="Amount",
                text="States",
                title="State-wise User vs Transaction Analysis",
                size="Users",
                color="States",
                labels={
                    "Users": "Registered Users",
                    "Amount": "Transaction Amount",
                    "States": "State"
                }
            ).update_traces(
                textposition="top center",
                marker=dict(size=16, opacity=0.75, line=dict(width=1, color="black"))
            ).update_layout(
                title={
                    "text": "State-wise User vs Transaction Analysis<br><sup>Registered Users vs Transaction Amount</sup>",
                    "x": 0.5
                },
                xaxis_title="Registered Users",
                yaxis_title="Transaction Amount",
                showlegend=False
            )
        )

    # 5. User Engagement and Growth Strategy
    elif case == "User Engagement and Growth Strategy":
        st.header("User Engagement and Growth Strategy")

        state_query = "SELECT DISTINCT States FROM Aggregated_Transaction ORDER BY States"
        state_list = run_query(state_query)["States"].dropna().tolist()
        default_index = state_list.index(selected_state) if selected_state in state_list else 0
        selected_state = st.selectbox("Choose State", state_list, index=default_index)

        col1, col2 = st.columns(2)

        query1 = """
        SELECT Year,
               SUM(App_Opens) AS Total_App_Opens
        FROM Aggregated_User
        WHERE States = %s AND Year >= 2020
        GROUP BY Year
        ORDER BY Year
        """
        df1 = run_query(query1, (selected_state,))

        with col1:
            plot_if_not_empty(
                df1,
                lambda d: px.line(
                    d,
                    x="Year",
                    y="Total_App_Opens",
                    markers=True,
                    title="App Opens by Year"
                )
            )

        query2 = """
        SELECT States,
               SUM(App_Opens) AS Total_App_Opens
        FROM Aggregated_User
        WHERE Year >= 2020
        GROUP BY States
        ORDER BY Total_App_Opens DESC
        LIMIT 10
        """
        df2 = run_query(query2)

        with col2:
            plot_if_not_empty(
                df2,
                lambda d: px.bar(
                    d,
                    x="States",
                    y="Total_App_Opens",
                    color="States",
                    title="Top States by App Opens"
                )
            )

        col3, col4 = st.columns(2)

        query3 = """
        SELECT District AS Districts,
               SUM(App_Opens) AS Total_App_Opens
        FROM Map_User
        WHERE States = %s AND Year = %s
        GROUP BY District
        ORDER BY Total_App_Opens DESC
        LIMIT 10
        """
        df3 = run_query(query3, (selected_state, selected_year))

        with col3:
            plot_if_not_empty(
                df3,
                lambda d: px.bar(
                    d,
                    x="Districts",
                    y="Total_App_Opens",
                    color="Districts",
                    title="District-wise App Opens"
                )
            )

        query4 = """
        SELECT u.Year,
               SUM(u.App_Opens) AS Total_App_Opens,
               SUM(t.Transaction_Count) AS Total_Transactions
        FROM Aggregated_User u
        JOIN Aggregated_Transaction t
          ON u.States = t.States
         AND u.Year = t.Year
        WHERE u.States = %s AND u.Year >= 2020
        GROUP BY u.Year
        ORDER BY u.Year
        """
        df4 = run_query(query4, (selected_state,))

        with col4:
            plot_if_not_empty(
                df4,
                lambda d: px.line(
                    d,
                    x="Year",
                    y=["Total_App_Opens", "Total_Transactions"],
                    markers=True,
                    title="Engagement vs Transactions"
                )
            )

        query5 = """
        SELECT Year,
               ROUND(SUM(App_Opens) / NULLIF(SUM(Registered_Users), 0), 2) AS Opens_Per_User
        FROM Aggregated_User
        WHERE States = %s AND Year >= 2020
        GROUP BY Year
        ORDER BY Year
        """
        df5 = run_query(query5, (selected_state,))

        plot_if_not_empty(
            df5,
            lambda d: px.area(
                d,
                x="Year",
                y="Opens_Per_User",
                title="User Retention Proxy: Opens Per User"
            )
        )

# -------------------------------
# Close Connection
# -------------------------------
conn.close()
