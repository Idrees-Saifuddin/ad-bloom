from app.ai.creative_director import ProductAnalysis


def test_text_fields_accept_lists_from_ai_output():
    analysis = ProductAnalysis(product_type=["shoulder bag", "handbag"], brand=[], target_audience_guess=["women"])

    assert analysis.product_type == "shoulder bag, handbag"
    assert analysis.brand is None
    assert analysis.target_audience_guess == "women"
