"""Custom exception classes for the insurance underwriting API"""


class CustomerNotFoundError(Exception):
    """Raised when a customer is not found in the database"""

    def __init__(self, customer_id: str):
        self.customer_id = customer_id
        super().__init__(f"Customer not found: {customer_id}")


class ThreadNotFoundError(Exception):
    """Raised when a conversation thread is not found"""

    def __init__(self, thread_id: str):
        self.thread_id = thread_id
        super().__init__(f"Thread not found: {thread_id}")


class AgentTimeoutError(Exception):
    """Raised when the AI agent doesn't respond within the timeout period"""

    def __init__(self, thread_id: str, timeout: int):
        self.thread_id = thread_id
        self.timeout = timeout
        super().__init__(
            f"Agent timeout on thread {thread_id} after {timeout} seconds"
        )


class DecisionParseError(Exception):
    """Raised when agent returns invalid decision format"""

    def __init__(self, message: str, raw_response: str | None = None):
        self.raw_response = raw_response
        super().__init__(message)
