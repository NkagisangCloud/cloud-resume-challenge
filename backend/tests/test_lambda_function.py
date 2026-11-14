import json
import os
from decimal import Decimal
from unittest.mock import patch

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")

import lambda_function  # noqa: E402


def fake_response(count):
    return {"Attributes": {"visitor_count": Decimal(count)}}


def test_returns_200_and_new_count():
    with patch.object(lambda_function, "table") as mock_table:
        mock_table.update_item.return_value = fake_response(5)
        result = lambda_function.lambda_handler({}, None)

    assert result["statusCode"] == 200
    assert json.loads(result["body"]) == {"visitor_count": 5}


def test_increments_the_visitors_item_by_one():
    with patch.object(lambda_function, "table") as mock_table:
        mock_table.update_item.return_value = fake_response(1)
        lambda_function.lambda_handler({}, None)

    kwargs = mock_table.update_item.call_args.kwargs
    assert kwargs["Key"] == {"id": "visitors"}
    assert kwargs["ExpressionAttributeValues"] == {":inc": 1}


def test_includes_cors_and_json_headers():
    with patch.object(lambda_function, "table") as mock_table:
        mock_table.update_item.return_value = fake_response(2)
        result = lambda_function.lambda_handler({}, None)

    assert result["headers"]["Access-Control-Allow-Origin"] == "*"
    assert result["headers"]["Content-Type"] == "application/json"
