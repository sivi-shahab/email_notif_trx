import base64

# String Base64
encoded = "dGVzdDpKaWUyTEhWV09CbkhFMU9RVVU3WGxwTFhpRlNPRlhINQ=="

# Decode
decoded_bytes = base64.b64decode(encoded)
decoded_string = decoded_bytes.decode('utf-8')

print(decoded_string)
