import os
import snowflake.connector
from cryptography.hazmat.primitives import serialization


def connect(role, schema="RAW"):
    with open(os.environ["SNOWFLAKE_KEY_PATH"], "rb") as f:
        key = serialization.load_pem_private_key(f.read(), password=None)
    der = key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        private_key=der,
        role=role,
        warehouse="COMPUTE_WH",
        database="PH_WAREHOUSE",
        schema=schema,
    )
