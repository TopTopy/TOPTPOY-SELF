import requests
from requests.exceptions import ConnectionError, Timeout, RequestException
try:
    response = requests.get("https://shibe.online/api/cats")
    response.raise_for_status()  
    data = response.json()
    print(data)
except ConnectionError:
    print("Failed to connect to the server. Please check your internet connection or the server status.")
except Timeout:
    print("The request timed out. Try again later.")
except RequestException as e:
    print(f"An error occurred: {e}")
