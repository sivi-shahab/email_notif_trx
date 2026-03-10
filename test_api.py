import requests

from src.utils.config import config
from src.utils.security_v3 import (
    SECURITY_req_access_token,
    call_SECURITY_check,
    decrypt_respons,
)


def cek_token():
    # print(SECURITY_req_access_token(client_id=config.app.openapi.client_id, client_secret=config.app.openapi.client_secret))
    slug =config.app.emx_flag_api.url
    url =f"{config.app.openapi.url}{slug}"
    print(slug)
    print(url)
    body ={
     "fid": "ABC123456",
     "flag": "1"
    }
    headers,payload,key_bytes,iv_bytes = call_SECURITY_check("POST",slug,body)
    try:
        response = requests.post(url, data=payload,headers=headers,verify='./bankmegalocal.crt')
        if response.status_code == 200:
            # response_json = response.json()
            response_json=decrypt_respons(response.text,key_bytes,iv_bytes)
            print(response_json)
        else:
            print(f"Attempt Failed with status code {response.status_code}")
            print(response.json())
    except Exception as e:
        print(e)





if __name__=='__main__':
    cek_token()
