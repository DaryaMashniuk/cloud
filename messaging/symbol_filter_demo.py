import json
 
import boto3
 
MY_SYMBOL = "GOLF"   
 
sqs = boto3.client("sqs")
sns = boto3.client("sns")
 
topic = sns.create_topic(Name="alerts-by-symbol")["TopicArn"]
urls = {}
for name, policy in (("all-symbols", None), ( MY_SYMBOL.lower()+"-only" , {"symbol": [MY_SYMBOL]})):
    url = sqs.create_queue(QueueName=name)["QueueUrl"]
    arn = sqs.get_queue_attributes(QueueUrl=url, AttributeNames=["QueueArn"])["Attributes"]["QueueArn"]
    attrs = {"RawMessageDelivery": "true"}
    if policy:
        attrs["FilterPolicy"] = json.dumps(policy)
    sns.subscribe(TopicArn=topic, Protocol="sqs", Endpoint=arn, Attributes=attrs)
    urls[name] = url
 
for sym in ("ALFA", "BRAVO", "ALFA", "CHARLIE"):
    sns.publish(TopicArn=topic, Message=json.dumps({"symbol": sym, "event": "anomaly"}),
                MessageAttributes={"symbol": {"DataType": "String", "StringValue": sym}})
 
for name, url in urls.items():
    got = sqs.receive_message(QueueUrl=url, MaxNumberOfMessages=10).get("Messages", [])
    print(f"очередь {name}: {len(got)} сообщ. {[json.loads(m['Body'])['symbol'] for m in got]}")
