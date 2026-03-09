from django.db import models
from django.core.validators import MinValueValidator,MaxValueValidator
# Create your models here.
class state(models.Model):
    state_code = models.AutoField(primary_key=True)
    state_name = models.CharField(max_length=20)

    def __str__(self):
        return self.state_name
    
class city(models.Model):
    city_code = models.AutoField(primary_key=True)
    city_name = models.CharField(max_length=20)
    state_code = models.ForeignKey(state,on_delete=models.CASCADE)

    def __str__(self):
        return self.city_name
    
class area(models.Model):
    area_code = models.AutoField(primary_key=True)
    area_name = models.CharField(max_length=20)
    area_pincode = models.CharField(max_length=6)
    city_code = models.ForeignKey(city,on_delete=models.CASCADE)

    def __str__(self):
        return self.area_name
    
class user(models.Model):
    username = models.CharField(max_length=20,primary_key=True)
    profile_picture = models.ImageField(upload_to='img/',default='img/default-profile-pic.png')
    firstname = models.CharField(max_length=10)
    lastname = models.CharField(max_length=10)
    useremail = models.EmailField()
    userphone = models.CharField(max_length=13)
    password = models.CharField(max_length=15)
    address = models.TextField()
    is_admin = models.BooleanField()
    Gender = models.CharField(max_length=1)
    area_code = models.ForeignKey(area,on_delete=models.CASCADE,default=1)
   

    def __str__(self):
        return self.username
    
class category(models.Model):
    cat_id = models.AutoField(primary_key=True)
    cat_name = models.CharField(max_length=20)
    cat_image = models.ImageField(upload_to='img/')

    def __str__(self):
        return self.cat_name
    
class sub_category(models.Model):
    sub_cat_id = models.AutoField(primary_key=True)
    sub_cat_name = models.CharField(max_length=20)
    cat_name = models.ForeignKey(category,on_delete=models.CASCADE,related_name='subcategories')
    sub_cat_image = models.ImageField(upload_to='img/')

    def __str__(self):
        return self.sub_cat_name
    
class brand(models.Model):
    brand_id = models.AutoField(primary_key=True)
    brand_name = models.CharField(max_length=20)
    brand_image = models.ImageField(upload_to='img/')

    def __str__(self):
        return self.brand_name
    


class product(models.Model):
    DIAL_COLORS = [
        ('Black', 'Black'),
        ('White', 'White'),
        ('Blue', 'Blue'),
        ('Green', 'Green'),
        ('Silver', 'Silver'),
        ('Gray', 'Gray'),
        ('Gold', 'Gold'),
        ('Rose Gold', 'Rose Gold'),
        ('Brown', 'Brown'),
        ('Red', 'Red'),
        ('Beige', 'Beige'),
        ('Skeleton', 'Skeleton'),
        ('Pink','Pink'),
    ]

    BELT_COLORS = [
        ('Black', 'Black'),
        ('Brown', 'Brown'),
        ('Blue', 'Blue'),
        ('Green', 'Green'),
        ('Silver', 'Silver'),
        ('Gold', 'Gold'),
        ('Rose Gold', 'Rose Gold'),
        ('White', 'White'),
        ('Gray', 'Gray'),
        ('Red', 'Red'),
        ('Beige', 'Beige'),
        ('Orange', 'Orange'),
         ('Pink','Pink'),
    ]

    product_id = models.AutoField(primary_key=True)
    sub_cat_id = models.ForeignKey(sub_category, on_delete=models.CASCADE, related_name='products')
    brand_id = models.ForeignKey(brand, on_delete=models.CASCADE)
    product_name = models.CharField(max_length=100)
    product_price = models.IntegerField()
    product_description = models.CharField(max_length=100)
    product_quantity_on_hand = models.IntegerField()
    watch_dial_color = models.CharField(max_length=20, choices=DIAL_COLORS, null=True, blank=True)
    watch_belt_color = models.CharField(max_length=20, choices=BELT_COLORS, null=True, blank=True)

    def __str__(self):
        return self.product_name

    
class image(models.Model):
    image_id = models.AutoField(primary_key=True)
    product_id = models.ForeignKey(product,on_delete=models.CASCADE,related_name='images')
    image_path = models.ImageField(upload_to='img/')
    image_description = models.CharField(max_length=100)

    def __str__(self):
        return self.image_description
    
class cart(models.Model):
    username = models.ForeignKey(user,on_delete=models.CASCADE)
    productid = models.ForeignKey(product,on_delete=models.CASCADE)
    qty = models.PositiveIntegerField(default=1)
    price = models.PositiveIntegerField()

    class Meta:
        unique_together = ('username','productid')

    def __str__(self):
        return f"{self.username} - {self.productid}"
    

class wishlist(models.Model):
    username = models.ForeignKey(user,on_delete=models.CASCADE)
    productid = models.ForeignKey(product,on_delete=models.CASCADE)

    class Meta:
        unique_together = ('username','productid')

    def __str__(self):
        return f"{self.username} - {self.productid}"
    
class offer(models.Model):
    offer_id = models.AutoField(primary_key=True)
    offer_name = models.CharField(max_length=20)
    offer_start_date = models.DateField()
    offer_end_date = models.DateField()
    offer_discount = models.DecimalField(max_digits=5,decimal_places=2)
    offer_image = models.ImageField(upload_to='img/')

    def __str__(self):
        return self.offer_name
    
class offer_details(models.Model):
    offer_id = models.ForeignKey(offer,on_delete=models.CASCADE,related_name='offer_set_id')
    product_id = models.ForeignKey(product,on_delete=models.CASCADE,related_name='offer_set_product_id')

    class Meta:
        unique_together = ('offer_id','product_id')

    def __str__(self):
        return f"{self.offer_id} - {self.product_id}"
    

class feedback_and_rating(models.Model):
    username = models.ForeignKey(user,on_delete=models.CASCADE)
    product_id = models.ForeignKey(product,on_delete=models.CASCADE)
    date_time = models.DateTimeField()
    feedback = models.CharField(max_length=200)
    rating = models.IntegerField(validators=[MinValueValidator(1),MaxValueValidator(5)])


    class Meta:
        unique_together = ('username','product_id')

    def __str__(self):
        return f"{self.username} - {self.product_id}"
    
class payment(models.Model):
    payment_id = models.AutoField(primary_key=True)
    payment_mode = models.CharField(max_length=20)
    payment_status = models.CharField(max_length=10)
    payment_date = models.DateField()

    def __str__(self):
        return f"{self.payment_mode} - {self.payment_status}"
    

     
class order(models.Model):
    order_id = models.CharField(max_length=10)
    username = models.ForeignKey(user,on_delete=models.CASCADE)
    payment_id = models.ForeignKey(payment,on_delete=models.CASCADE)
    order_date_time = models.DateTimeField()
    order_amount = models.IntegerField()
    is_cancel = models.BooleanField(null=True)
    cancel_order_description = models.CharField(max_length=100,null=True)
    cancel_order_datetime = models.DateTimeField(null=True)
    delivery_status = models.CharField(max_length=10,null=True)

    def __str__(self):
        return self.order_id
    
class order_det(models.Model):
    order_id = models.ForeignKey(order,on_delete=models.CASCADE)
    product_id = models.ForeignKey(product,on_delete=models.CASCADE)
    qty = models.IntegerField()
    price = models.PositiveBigIntegerField()
    delivery_datetime = models.DateTimeField(null=True)
   
    class Meta:
        unique_together = ('order_id','product_id')


    def __str__(self):
        return f"{self.order_id} - {self.product_id}"
    
