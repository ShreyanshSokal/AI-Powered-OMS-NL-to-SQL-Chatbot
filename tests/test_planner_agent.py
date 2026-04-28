from agents.planner_agent import PlannerAgent


def test_compare_last_week_this_week_plan_uses_tools_not_sql() -> None:
    plan = PlannerAgent().create_plan("Compare last week vs this week orders")

    assert "sql" not in str(plan).lower()
    assert plan["steps"][0]["tool"] == "get_sales_analytics"
    assert plan["steps"][1]["params"]["date_range"] == "this_week"
    assert plan["steps"][2]["operation"] == "compare"


def test_declining_products_plan() -> None:
    plan = PlannerAgent().create_plan("Top 5 products with declining sales")

    assert plan["steps"][0]["params"]["group_by"] == "product"
    assert plan["steps"][2]["operation"] == "find_declines"
