{
    "name": "Jhon Custom Masking",
    "summary": "Encrypts sensitive HR employee fields in the database via Crypto Vault.",
    "author": "Jhon Joseph Abie",
    "website": "joniquestnew@gmail.com",
    "version": "18.0.1.0.0", 
    "category": "Tools",
    "license": "AGPL-3",
    "depends": [
        "base", 
        "hr"
    ],
    "external_dependencies": {
        "python": [
            "cryptography", 
        ],
    },
    "data": [
        "data/cron.xml",
    ],
    "installable": True,
    "application": False,
}