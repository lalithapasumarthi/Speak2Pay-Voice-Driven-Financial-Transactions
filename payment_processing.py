from pymongo import MongoClient
from datetime import datetime

class PaymentProcessor:
    """Handles payment processing, including balance checks and transaction updates."""

    def __init__(self, db_url="mongodb://localhost:27017/", db_name="speak2pay"):
        # MongoDB setup
        self.client = MongoClient(db_url)
        self.db = self.client[db_name]
        self.accounts_collection = self.db["accounts"]
        self.transactions_collection = self.db["transaction"]

    def get_balance(self, account_no):
        """Retrieve balance for the specified account number."""
        account = self.accounts_collection.find_one({"account_no": account_no})
        return account.get("balance", 0) if account else 0

    def is_payee_exists(self, payee):
        """Check if the payee exists in the database."""
        return self.accounts_collection.find_one({"name": payee}) is not None

    def check_balance(self, account_no, amount):
        """Check if the account has sufficient balance."""
        balance = self.get_balance(account_no)
        return balance >= amount

    def update_transaction(self, payer_account_no, payee, amount):
        """Update the transaction details in MongoDB, with balance check."""
        if not self.check_balance(payer_account_no, amount):
            print("Insufficient balance.")
            return False

        # Deduct from payer and add to payee
        self.accounts_collection.update_one(
            {"account_no": payer_account_no}, {"$inc": {"balance": -amount}}
        )
        self.accounts_collection.update_one(
            {"name": payee}, {"$inc": {"balance": amount}}
        )

        # Log the transaction
        transaction = {
            "payer_account_no": payer_account_no,
            "payee": payee,
            "amount": amount,
            "timestamp": datetime.now()
        }
        self.transactions_collection.insert_one(transaction)
        print("Transaction logged successfully.")
        return True
