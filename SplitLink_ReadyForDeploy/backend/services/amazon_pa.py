import os
# Stub for Amazon Product Advertising API calls. Implement signing or use an official client.
def search_amazon_by_keywords(keywords, country='in'):
    if not os.environ.get('AMAZON_ACCESS_KEY') or not os.environ.get('AMAZON_SECRET_KEY'):
        return [{'asin':'B07XJ8C8F5','title':'Sample Product A','price':'₹499'},{'asin':'B08EXAMPLE2','title':'Sample Product B','price':'₹799'}]
    # TODO: implement signed requests or use python-amazon-paapi
    return [{'asin':'B07XJ8C8F5','title':'Sample Product A','price':'₹499'}]
