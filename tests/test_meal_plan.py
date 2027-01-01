"""Tests for the meal plan core module."""

from unittest.mock import AsyncMock, patch

from grocy_mcp.core.meal_plan import (
    meal_plan_add,
    meal_plan_list,
    meal_plan_remove,
    meal_plan_shopping,
)


async def test_meal_plan_list():
    client = AsyncMock()
    client.get_objects.side_effect = [
        # meal_plan
        [
            {"id": 1, "day": "2026-04-05", "recipe_id": 1, "type": "recipe", "note": ""},
            {"id": 2, "day": "2026-04-06", "recipe_id": None, "type": "note", "note": "Eat out"},
        ],
        # recipes
        [{"id": 1, "name": "Pancakes"}],
        # sections
        [],
    ]
    result = await meal_plan_list(client)
    assert "2026-04-05" in result
    assert "Pancakes" in result
    assert "Eat out" in result
    assert "[1]" in result
    assert "[2]" in result


async def test_meal_plan_list_empty():
    client = AsyncMock()
    client.get_objects.return_value = []
    result = await meal_plan_list(client)
    assert result == "No meal plan entries found."


async def test_meal_plan_add_recipe():
    client = AsyncMock()
    client.create_object.return_value = 10
    with patch("grocy_mcp.core.meal_plan.resolve_recipe", return_value=5):
        result = await meal_plan_add(client, "2026-04-07", recipe="Pancakes")
    client.create_object.assert_called_once_with(
        "meal_plan", {"day": "2026-04-07", "recipe_id": 5, "type": "recipe"}
    )
    assert "2026-04-07" in result
    assert "'Pancakes'" in result


async def test_meal_plan_add_note():
    client = AsyncMock()
    client.create_object.return_value = 11
    result = await meal_plan_add(client, "2026-04-08", note="Leftovers")
    client.create_object.assert_called_once_with(
        "meal_plan", {"day": "2026-04-08", "type": "note", "note": "Leftovers"}
    )
    assert "2026-04-08" in result
    assert "'Leftovers'" in result


async def test_meal_plan_remove():
    client = AsyncMock()
    result = await meal_plan_remove(client, 3)
    client.delete_object.assert_called_once_with("meal_plan", 3)
    assert "3" in result
    assert "removed" in result.lower()


def _shopping_client(entries):
    client = AsyncMock()
    recipes = [
        {"id": 1, "name": "Pancakes", "type": "normal"},
        {"id": 2, "name": "Omelette", "type": "normal"},
        {"id": -3, "name": "2026-04-05#1", "type": "mealplan-shadow"},
        {"id": -4, "name": "2026-04-10#2", "type": "mealplan-shadow"},
    ]
    client.get_objects.side_effect = [entries, recipes]
    return client


_ENTRIES = [
    {"id": 1, "day": "2026-04-05", "recipe_id": 1, "type": "recipe", "recipe_servings": 4},
    {"id": 2, "day": "2026-04-10", "recipe_id": 2, "type": "recipe", "recipe_servings": 1},
    {"id": 3, "day": "2026-04-10", "recipe_id": None, "type": "note"},
]


async def test_meal_plan_shopping():
    client = _shopping_client(_ENTRIES)
    result = await meal_plan_shopping(client)
    assert [c.args[0] for c in client.add_recipe_to_shopping_list.call_args_list] == [-3, -4]
    assert "Pancakes (4 servings)" in result
    assert "2 meal plan entries" in result


async def test_meal_plan_shopping_date_filter():
    client = _shopping_client(_ENTRIES)
    await meal_plan_shopping(client, start_date="2026-04-06", end_date="2026-04-12")
    client.add_recipe_to_shopping_list.assert_called_once_with(-4)


async def test_meal_plan_add_servings_section_and_product_listing():
    client = AsyncMock()
    client.create_object.return_value = 9
    client.get_objects.return_value = [{"id": 2, "name": "Dinner"}]
    with patch("grocy_mcp.core.meal_plan.resolve_recipe", return_value=5):
        await meal_plan_add(client, "2026-04-07", recipe="Soup", servings=3, section="dinner")
    data = client.create_object.call_args.args[1]
    assert (data["recipe_servings"], data["section_id"]) == (3, 2)

    entry = {"id": 1, "day": "2026-04-07", "type": "product", "product_id": 8, "product_amount": 2}
    client.get_objects.side_effect = [[entry], [], [], [{"id": 8, "name": "Yogurt"}]]
    assert "Yogurt x 2" in await meal_plan_list(client)


async def test_meal_plan_shopping_no_recipes():
    client = AsyncMock()
    client.get_objects.return_value = [
        {"id": 1, "day": "2026-04-05", "recipe_id": None, "type": "note", "note": "Eat out"},
    ]
    result = await meal_plan_shopping(client)
    assert "No recipes found" in result
