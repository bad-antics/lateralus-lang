# Tutorial: Building a Warehouse Inventory Tracker with HashMap

Welcome to the Lateralus Standard Library tutorial! In this guide, we will explore the `HashMap` collection module (`std::collections::hashmap`) by building a practical inventory tracker for a warehouse. 

By the end of this tutorial, you will know how to:
- Initialize and populate a `HashMap`.
- Query values safely using fallback patterns.
- Mutate and update key-value pairs in pipelines.
- Iterate over inventory items using Lateralus functional combinators.

---

## 1. The Inventory Data Structure

In our warehouse, items are tracked by a unique string SKU (Stock Keeping Unit). The value associated with each SKU is our `ItemRecord` record, which stores the item's name, unit price, and current stock quantity.

```lateralus
use std::collections::hashmap::HashMap;

record ItemRecord {
    name: String,
    price: Float,
    stock: Int,
}

fn create_inventory() -> HashMap<String, ItemRecord> {
    let mut inv = HashMap::new();
    
    inv.insert("SKU-