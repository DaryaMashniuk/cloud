"""Условная запись итогов расчёта риска (Вариант 7: GOLF) в DynamoDB."""
import os
import boto3
from botocore.exceptions import ClientError

ddb = boto3.client("dynamodb", endpoint_url=os.getenv("AWS_ENDPOINT_URL", "http://localhost:5001"))
TABLE = "quantflow-var07-risk-results"

try:
    ddb.create_table(
        TableName=TABLE,
        BillingMode="PAY_PER_REQUEST",
        KeySchema=[{"AttributeName": "symbol", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "symbol", "AttributeType": "S"}],
    )
except ddb.exceptions.ResourceInUseException:
    pass


def reset_item():
    ddb.put_item(
        TableName=TABLE,
        Item={
            "symbol": {"S": "GOLF"},
            "completed_parts": {"N": "0"},
            "var99": {"N": "0"},
            "version": {"N": "0"},
        },
    )


def read_item():
    it = ddb.get_item(TableName=TABLE, Key={"symbol": {"S": "GOLF"}}, ConsistentRead=True)["Item"]
    return int(it["completed_parts"]["N"]), float(it["var99"]["N"]), int(it["version"]["N"])


def conditional_update(part_delta, new_var99, snapshot=None, max_retries=5):
    attempts = 0
    while attempts < max_retries:
        attempts += 1
        parts, _, ver = snapshot if (snapshot and attempts == 1) else read_item()
        try:
            ddb.update_item(
                TableName=TABLE,
                Key={"symbol": {"S": "GOLF"}},
                UpdateExpression="SET completed_parts = :p, var99 = :var, version = :new",
                ConditionExpression="attribute_not_exists(version) OR version = :v",
                ExpressionAttributeValues={
                    ":p": {"N": str(parts + part_delta)},
                    ":var": {"N": str(new_var99)},
                    ":new": {"N": str(ver + 1)},
                    ":v": {"N": str(ver)},
                },
            )
            return attempts
        except ClientError as e:
            if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise
            print(f"  конфликт версии {ver}: запись отклонена, перечитываем актуальное состояние")
    raise RuntimeError("Превышено число попыток оптимистической блокировки")


if __name__ == "__main__":
    reset_item()
    snap_a, snap_b = read_item(), read_item()  # два обработчика одновременно прочитали version = 0
    na = conditional_update(1, 51234.50, snap_a)
    nb = conditional_update(1, 51480.25, snap_b)
    final_parts, final_var, final_ver = read_item()
    print(f"итог: completed_parts={final_parts} (ожидалось 2), var99={final_var}, "
          f"version={final_ver}, попыток A={na}, B={nb}")