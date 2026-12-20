TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_customer",
            "description": (
                "Find a specific customer by their email address. "
                "Use this tool when customer-specific information "
                "is needed."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "email": {
                        "type": "string",
                        "description": ("The customer's email address."),
                    },
                },
                "required": ["email"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_subscription",
            "description": (
                "Get the subscription of a specific customer using the customer's ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "integer",
                        "description": (
                            "The ID of the customer whose "
                            "subscription should be retrieved."
                        ),
                    },
                },
                "required": ["customer_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_payments_for_subscription",
            "description": (
                "Get the payment history for a specific "
                "customer subscription. Use this tool when "
                "investigating billing, payment, duplicate "
                "charge, or refund-related issues."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "subscription_id": {
                        "type": "integer",
                        "description": (
                            "The subscription ID whose payment "
                            "history should be retrieved."
                        ),
                    },
                },
                "required": ["subscription_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_knowledge",
            "description": (
                "Search internal company policies and knowledge within one "
                "or more relevant knowledge domains. "
                "Choose every domain that may contain information required "
                "to answer the user's question. "
                "Use multiple domains when the question spans multiple "
                "company policies."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "A concise semantic search query describing "
                            "the exact policy or company information needed."
                        ),
                    },
                    "domains": {
                        "type": "array",
                        "items": {
                            "type": "string",
                            "enum": [
                                "general",
                                "refund",
                                "billing",
                                "support",
                                "equipment",
                                "security",
                                "data_governance",
                                "incident",
                            ],
                        },
                        "minItems": 1,
                        "uniqueItems": True,
                        "description": (
                            "Knowledge domains that may contain the answer. "
                            "Use all relevant domains. "
                            "Examples: refund questions usually use ['refund']; "
                            "payment retention may use ['billing', 'data_governance']; "
                            "urgent security incidents may use "
                            "['security', 'incident', 'support']."
                        ),
                    },
                },
                "required": [
                    "query",
                    "domains",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_request",
            "description": (
                "Create a customer operations request when a real "
                "customer issue needs to be recorded or processed. "
                "Use this for support, billing, refund, sales, or "
                "other customer-specific cases. For refund requests, "
                "payment_id and refund_amount must also be provided. "
                "Do not create a request for general informational "
                "questions."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {
                        "type": "integer",
                        "description": (
                            "The ID of the customer associated with the request."
                        ),
                    },
                    "request_type": {
                        "type": "string",
                        "enum": [
                            "sales",
                            "support",
                            "billing",
                            "refund",
                            "other",
                        ],
                        "description": ("The type of customer request."),
                    },
                    "subject": {
                        "type": "string",
                        "description": (
                            "A concise title describing the customer issue."
                        ),
                    },
                    "content": {
                        "type": "string",
                        "description": (
                            "A factual description of the customer "
                            "issue and relevant known details."
                        ),
                    },
                    "priority": {
                        "type": "string",
                        "enum": [
                            "low",
                            "normal",
                            "high",
                            "urgent",
                        ],
                        "description": ("The priority of the request."),
                    },
                    "payment_id": {
                        "type": ["integer", "null"],
                        "description": (
                            "The payment associated with the request. "
                            "Required for refund requests."
                        ),
                    },
                    "refund_amount": {
                        "type": ["number", "null"],
                        "description": (
                            "The requested refund amount. Required for refund requests."
                        ),
                    },
                },
                "required": [
                    "customer_id",
                    "request_type",
                    "subject",
                    "content",
                    "priority",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_refund_review_task",
            "description": (
                "Create a human review task for a refund that requires "
                "manual approval. Use this after creating the refund request "
                "and before creating the refund approval. Do not use this "
                "for refunds that can be processed automatically."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "request_id": {
                        "type": "integer",
                        "description": "The existing refund request ID.",
                    },
                    "customer_name": {
                        "type": "string",
                        "description": "The customer's real name.",
                    },
                    "customer_email": {
                        "type": "string",
                        "description": "The customer's real email address.",
                    },
                    "payment_id": {
                        "type": "integer",
                        "description": "The payment being reviewed for refund.",
                    },
                    "refund_amount": {
                        "type": "number",
                        "description": "The requested refund amount.",
                    },
                    "currency": {
                        "type": "string",
                        "description": "The payment currency.",
                    },
                    "reason": {
                        "type": "string",
                        "description": (
                            "A factual summary of why the customer "
                            "requested the refund."
                        ),
                    },
                },
                "required": [
                    "request_id",
                    "customer_name",
                    "customer_email",
                    "payment_id",
                    "refund_amount",
                    "currency",
                    "reason",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_refund_approval",
            "description": (
                "Create a pending manager approval request for a "
                "customer refund. Use this only when company policy "
                "requires human approval before the refund can proceed. "
                "This tool does not approve or execute the refund."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "request_id": {
                        "type": "integer",
                        "description": (
                            "The existing refund request ID associated "
                            "with this approval."
                        ),
                    },
                    "customer_id": {
                        "type": "integer",
                        "description": ("The customer requesting the refund."),
                    },
                    "payment_id": {
                        "type": "integer",
                        "description": ("The payment that would be refunded."),
                    },
                    "refund_amount": {
                        "type": "number",
                        "description": ("The requested refund amount."),
                    },
                    "currency": {
                        "type": "string",
                        "description": ("The payment currency, for example USD."),
                    },
                    "reason": {
                        "type": "string",
                        "description": (
                            "The factual reason for requesting the refund."
                        ),
                    },
                },
                "required": [
                    "request_id",
                    "customer_id",
                    "payment_id",
                    "refund_amount",
                    "currency",
                    "reason",
                ],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_approval",
            "description": (
                "Get the current status and details of a specific "
                "approval request. Use this to check whether a "
                "human reviewer has approved, rejected, or has not "
                "yet reviewed an action."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "approval_id": {
                        "type": "integer",
                        "description": ("The approval request ID."),
                    },
                },
                "required": ["approval_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "execute_automatic_refund",
            "description": (
                "Execute an automatic full refund for a low-risk "
                "customer refund request. Use this only after checking "
                "the relevant refund policy and customer/payment data. "
                "The backend will independently enforce refund eligibility, "
                "including the automatic refund limit, fraud checks, "
                "payment status, ownership, and Enterprise restrictions."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "request_id": {
                        "type": "integer",
                        "description": ("The existing refund request ID."),
                    },
                    "payment_id": {
                        "type": "integer",
                        "description": ("The payment to refund."),
                    },
                    "refund_amount": {
                        "type": "number",
                        "description": ("The full refund amount."),
                    },
                },
                "required": [
                    "request_id",
                    "payment_id",
                    "refund_amount",
                ],
                "additionalProperties": False,
            },
        },
    },
]
