import os

import streamlit as st

from database_client import query_dataframe


def connection_scope():
    keys = (
        "PAYLENS_DB_NAME",
        "PGHOST",
        "PGHOSTADDR",
        "PGPORT",
        "PGUSER",
        "PGSERVICE",
        "PGSERVICEFILE"
    )

    return tuple(os.getenv(key, "") for key in keys)


@st.cache_data(
    ttl=60,
    max_entries=8,
    show_spinner=False
)
def cached_query(sql, source):
    # Include the connection scope in the cache key.
    return query_dataframe(sql)


def load_snapshot(sql):
    return cached_query(sql, connection_scope())


def clear_snapshot():
    cached_query.clear()
