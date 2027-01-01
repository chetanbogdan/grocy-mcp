"""Core shopping list management functions for Grocy."""

from __future__ import annotations

from grocy_mcp.client import GrocyClient
from grocy_mcp.core.resolve import resolve_product


async def shopping_list_view(client: GrocyClient, list_id: int = 1) -> str:
    """Return a formatted view of the shopping list."""
    items = await client.get_shopping_list(list_id)
    if not items:
        return "No shopping list items found."

    products = {p["id"]: p for p in await client.get_objects("products")}
    units = {u["id"]: u.get("name", "") for u in await client.get_objects("quantity_units")}
    conversions = await client.get_objects("quantity_unit_conversions_resolved")
    factors = {(c["product_id"], c["from_qu_id"], c["to_qu_id"]): c["factor"] for c in conversions}

    lines = [f"Shopping list #{list_id}:"]
    for item in items:
        product_id = item.get("product_id")
        product = products.get(product_id, {})
        name = product.get("name", f"Product {product_id}") if product_id else "(no product)"
        amount = item.get("amount", 1)
        note = item.get("note")
        # Rows store the amount in the stock unit; qu_id is only the unit Grocy displays
        stock_qu, shown_qu = product.get("qu_id_stock"), item.get("qu_id")
        factor = factors.get((product_id, stock_qu, shown_qu))
        quantity = f"{amount} {units.get(stock_qu, '')}".strip()
        if factor is not None and shown_qu != stock_qu:
            shown = f"{float(amount) * float(factor):g} {units.get(shown_qu, '')}".strip()
            quantity = f"{shown} (= {quantity} in stock unit)"
        line = f"  [{item['id']}] {name} — {quantity}"
        if int(item.get("done") or 0):
            line += " [done]"
        if note:
            line += f" ({note})"
        lines.append(line)

    return "\n".join(lines)


async def shopping_list_add(
    client: GrocyClient,
    product: str,
    amount: float = 1.0,
    list_id: int = 1,
    note: str | None = None,
) -> str:
    """Add a product to the shopping list."""
    product_id = await resolve_product(client, product)
    item_id = await client.add_shopping_list_item(product_id, amount, list_id, note)
    return f"Added {amount} of '{product}' to shopping list (item ID {item_id})."


async def shopping_list_update(client: GrocyClient, item_id: int, data: dict) -> str:
    """Update a shopping list item by its ID."""
    await client.update_shopping_list_item(item_id, data)
    return f"Shopping list item {item_id} updated."


async def shopping_list_set_amount(client: GrocyClient, item_id: int, amount: float) -> str:
    """Set the amount for a shopping list item."""
    await client.update_shopping_list_item(item_id, {"amount": amount})
    return f"Shopping list item {item_id} amount set to {amount}."


async def shopping_list_set_note(client: GrocyClient, item_id: int, note: str) -> str:
    """Set or update the note for a shopping list item."""
    await client.update_shopping_list_item(item_id, {"note": note})
    return f"Shopping list item {item_id} note set to '{note}'."


async def shopping_list_remove(client: GrocyClient, item_id: int) -> str:
    """Remove a shopping list item by its ID."""
    await client.remove_shopping_list_item(item_id)
    return f"Shopping list item {item_id} removed."


async def shopping_list_clear(client: GrocyClient, list_id: int = 1) -> str:
    """Clear all items from a shopping list."""
    await client.clear_shopping_list(list_id)
    return f"Shopping list #{list_id} cleared."


async def shopping_list_add_missing(client: GrocyClient, list_id: int = 1) -> str:
    """Add missing products (below min stock) to the shopping list."""
    await client.add_missing_products_to_shopping_list(list_id)
    return f"Missing products added to shopping list #{list_id}."
