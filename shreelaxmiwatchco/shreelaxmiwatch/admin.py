from django.contrib import admin
from .models import *
# Register your models here.
class userdet(admin.ModelAdmin):
    list_display =['username','Gender','useremail','userphone']

admin.site.register(user,userdet)

class catdet(admin.ModelAdmin):
    list_display =['cat_id','cat_name']

admin.site.register(category,catdet)

class subcatdet(admin.ModelAdmin):
    list_display =['sub_cat_id','sub_cat_name']

admin.site.register(sub_category,subcatdet)

class branddet(admin.ModelAdmin):
    list_display =['brand_id','brand_name']

admin.site.register(brand,branddet)

class productdet(admin.ModelAdmin):
    list_display = ['product_id','product_name','product_price','product_quantity_on_hand']

admin.site.register(product,productdet)

class imagedet(admin.ModelAdmin):
    list_display = ['image_id','product_id','image_path','image_description']

admin.site.register(image,imagedet)

class cartdet(admin.ModelAdmin):
    list_display = ['username','productid','price','qty']

admin.site.register(cart,cartdet)

class wishlistdet(admin.ModelAdmin):
    list_display = ['username','productid']

admin.site.register(wishlist,wishlistdet)

class offerdet(admin.ModelAdmin):
    list_display = ['offer_id','offer_name','offer_start_date','offer_end_date','offer_discount']

admin.site.register(offer,offerdet)

class offerdetdet(admin.ModelAdmin):
    list_display = ['offer_id','product_id']

admin.site.register(offer_details,offerdetdet)

class feedbackrating(admin.ModelAdmin):
    list_display = ['username','product_id','feedback','rating']

admin.site.register(feedback_and_rating,feedbackrating)

class statedet(admin.ModelAdmin):
    list_display = ['state_code','state_name']

admin.site.register(state,statedet)

class citydet(admin.ModelAdmin):
    list_display = ['city_code','city_name','state_code']

admin.site.register(city,citydet)

class areadet(admin.ModelAdmin):
    list_display = ['area_code','area_name','area_pincode','city_code']

admin.site.register(area,areadet)

class orderdet(admin.ModelAdmin):
    list_display = ['order_id','username','payment_id','order_date_time','order_amount']

admin.site.register(order,orderdet)

class orderdetdet(admin.ModelAdmin):
    list_display =['order_id','product_id','qty','price','delivery_datetime']

admin.site.register(order_det,orderdetdet)

class paymentdet(admin.ModelAdmin):
    list_display = ['payment_id','payment_mode','payment_status','payment_date']

admin.site.register(payment,paymentdet)
