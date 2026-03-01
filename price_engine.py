from scrapers.wholefoods_scraper import search_wholefoods_multiple
import streamlit as st
from scrapers.target_scraper import search_target_multiple
import json

def load_products():
    with open("products.json", "r") as f:
        return json.load(f)
import json

def load_products():
    with open("products.json", "r") as f:
        return json.load(f)

@st.cache_data(ttl=600)
def get_target_prices_cached(items_tuple):
    from scrapers.target_scraper import search_target_multiple
    return search_target_multiple(list(items_tuple))


@st.cache_data(ttl=600)
def get_wholefoods_prices_cached(items_tuple):
    from scrapers.wholefoods_scraper import search_wholefoods_multiple
    return search_wholefoods_multiple(list(items_tuple))


def search_multiple_items(items, allowed_stores=None):

    results = {}
    split_total = 0

    items_tuple = tuple(sorted(items))

    target_prices = get_target_prices_cached(items_tuple)
    wholefoods_prices = get_wholefoods_prices_cached(items_tuple)

    target_total = 0
    wholefoods_total = 0

    # Calculate single-store totals first
    for item in items:
        if target_prices.get(item) is not None:
            target_total += target_prices[item]
        else:
            target_total = None
            break

    for item in items:
        if wholefoods_prices.get(item) is not None:
            wholefoods_total += wholefoods_prices[item]
        else:
            wholefoods_total = None
            break

    # Now calculate cheapest per-item split
    for item in items:

        options = []

        if target_prices.get(item) is not None:
            options.append(("Target", target_prices[item]))

        if wholefoods_prices.get(item) is not None:
            options.append(("Whole Foods", wholefoods_prices[item]))

        if options:
            cheapest_store, cheapest_price = min(options, key=lambda x: x[1])

            results[item] = {
                "store": cheapest_store,
                "price": cheapest_price
            }

            split_total += cheapest_price
        else:
            results[item] = None

    # Determine best single-store
    store_totals = {}

    if target_total is not None:
        store_totals["Target"] = target_total

    if wholefoods_total is not None:
        store_totals["Whole Foods"] = wholefoods_total

    if store_totals:
        best_store = min(store_totals, key=store_totals.get)
        best_store_total = store_totals[best_store]
    else:
        best_store = None
        best_store_total = None

    return results, split_total, best_store, best_store_total