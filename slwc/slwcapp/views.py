from django.shortcuts import render,HttpResponse,redirect,get_object_or_404
from .models import *
from django.contrib.auth.hashers import make_password
from django.contrib.auth.hashers import check_password
from django.contrib import messages
from datetime import date,datetime
from django.db.models import Q
from django.db.models import Avg
from decimal import Decimal
from django.http import JsonResponse
from .forms import *
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from decimal import Decimal
import razorpay
from django.conf import settings
import logging
from django.http import Http404
logger = logging.getLogger(__name__)

def index(request):
    if 'email' in request.session:
        loggedin = True
        
    else:
        loggedin = False

    branddata = brand.objects.all()
    categorydata = category.objects.all()
    offer_data = offer.objects.all()

    best_offers_list = offer.objects.all().order_by('-offer_discount')[:2]

    # Get the products related to the best offers
    offer_product_details = []
    for offer_item in best_offers_list:
        offer_product_details.append({
            'offer': offer_item,
            'products': offer_details.objects.filter(offer_id=offer_item)
        })

    query = request.GET.get('query', '').strip()  

    if query:
        
        products = product.objects.filter(
            Q(product_name__icontains=query) |  
            Q(product_description__icontains=query) | 
            Q(sub_cat_id__sub_cat_name__icontains=query) |  
            Q(sub_cat_id__cat_name__cat_name__icontains=query) |  
            Q(brand_id__brand_name__icontains=query) 
        )

        for product_item in products:
            active_offers = []
            best_discount = 0
            original_price = product_item.product_price

            for offer_detail in product_item.offer_set_product_id.all():
                offerdet = offer_detail.offer_id
                if offerdet.offer_start_date <= date.today() <= offerdet.offer_end_date:
                    discount = offerdet.offer_discount
                    active_offers.append({
                        'offer_name': offerdet.offer_name,
                        'discount': discount,
                        'start_date': offerdet.offer_start_date,
                        'end_date': offerdet.offer_end_date,
                    })
                    best_discount = max(best_discount, discount)

            product_item.discounted_price = original_price * (1 - best_discount / 100) if best_discount else None
            product_item.original_price = original_price
            product_item.active_offers = active_offers

            # product_batches = [products[i:i + 3]for i in range(0,len(products),3)]
    else:
        products = []


    recent_product = product.objects.prefetch_related('images').order_by('-product_id')[:8]

    for product_item in recent_product:
        active_offers = []
        best_discount = 0
        original_price = product_item.product_price

        for offer_detail in product_item.offer_set_product_id.all():
            offerdet = offer_detail.offer_id
            if offerdet.offer_start_date <= date.today() <= offerdet.offer_end_date:
                discount = offerdet.offer_discount
                active_offers.append({
                    'offer_name': offerdet.offer_name,
                    'discount': discount,
                    'start_date': offerdet.offer_start_date,
                    'end_date': offerdet.offer_end_date,
                })
                best_discount = max(best_discount, discount)

        product_item.discounted_price = original_price * (1 - best_discount / 100) if best_discount else None
        product_item.original_price = original_price
        product_item.active_offers = active_offers

        reviews = feedback_and_rating.objects.filter(product_id=product_item)
        total_review = reviews.count()
        avrage_rating = reviews.aggregate(Avg('rating'))['rating__avg']
        avrage_rating = avrage_rating if avrage_rating is not None else 0 
        full_star = int(avrage_rating)
        half_star = 1 if (avrage_rating - full_star) >= 0.5 else 0
        empty_star = 5 - full_star - half_star

        full_star_list = [True] * full_star
        half_star_list = [True] * half_star
        empty_star_list = [True] * empty_star

        product_item.avg_rating = avrage_rating
        product_item.total_reviews = total_review
        product_item.full_star_list = full_star_list
        product_item.half_star_list = half_star_list
        product_item.empty_star_list = empty_star_list
 
    most_discounted_products = product.objects.prefetch_related('images').all()

    product_discounts = []
    
    for product_item in most_discounted_products:
        active_offers = []
        best_discount = 0
        original_price = product_item.product_price

        for offer_detail in product_item.offer_set_product_id.all():
            offerdet = offer_detail.offer_id
            if offerdet.offer_start_date <= date.today() <= offerdet.offer_end_date:
                discount = offerdet.offer_discount
                active_offers.append({
                    'offer_name': offerdet.offer_name,
                    'discount': discount,
                    'start_date': offerdet.offer_start_date,
                    'end_date': offerdet.offer_end_date,
                })
                best_discount = max(best_discount, discount)

        discounted_price = original_price * (1 - best_discount / 100) if best_discount else None
        product_discounts.append({
            'product': product_item,
            'discounted_price': discounted_price,
            'original_price': original_price,
            'active_offers': active_offers,
            'best_discount': best_discount,
        })
    
    top_discounted_products = sorted(product_discounts, key=lambda x: x['best_discount'], reverse=True)[:8]

    for product_item in top_discounted_products:
       
        pro = product_item['product']  
        pro.discounted_price = product_item['discounted_price']
        pro.original_price = product_item['original_price']
        pro.active_offers = product_item['active_offers']
        reviews = feedback_and_rating.objects.filter(product_id=pro)
        total_review = reviews.count()
        
        avrage_rating = reviews.aggregate(Avg('rating'))['rating__avg']
        avrage_rating = avrage_rating if avrage_rating is not None else 0

        full_star = int(avrage_rating)
        half_star = 1 if (avrage_rating - full_star) >= 0.5 else 0
        empty_star = 5 - full_star - half_star

        full_star_list = [True] * full_star
        half_star_list = [True] * half_star
        empty_star_list = [True] * empty_star

        pro.avg_rating = avrage_rating
        pro.total_reviews = total_review
        pro.full_star_list = full_star_list
        pro.half_star_list = half_star_list
        pro.empty_star_list = empty_star_list


    return render(request, 'index.html', {
        'catdata': categorydata,
        'branddata': branddata,
        'loggedin': loggedin,
        'offer_data': offer_data,
        'recent_product': recent_product,
        'top_discounted_products': [item['product'] for item in top_discounted_products], 
        'query': query,
        'products': products, 
        'offer_product_details':offer_product_details,
    })

    
def contact(request):
    if 'email' in request.session:
        categorydata = category.objects.all()
        return render(request,'contact.html',{'catdata':categorydata,'loggedin':True})
    else:
        categorydata = category.objects.all()
        return render(request,'contact.html',{'catdata':categorydata})


def shop(request, id=None, filter_type=None):
    if 'email' in request.session:
        loggedin = True
    else:
        loggedin = False

    
    productdata = product.objects.prefetch_related('images', 'offer_set_product_id')

    if filter_type == 'category':
        subcategories = sub_category.objects.filter(cat_name=id)
        productdata = productdata.filter(sub_cat_id__in=subcategories)
    elif filter_type == 'brand':
        productdata = productdata.filter(brand_id=id)
    elif filter_type == 'offer':
        offerdet = offer_details.objects.filter(offer_id=id)
        offer_object = offer.objects.get(offer_id=id)
        today = timezone.now().date()
        if offer_object.offer_start_date <= today <= offer_object.offer_end_date:
            product_ids = offerdet.values_list('product_id', flat=True)
            productdata = productdata.filter(product_id__in=product_ids)
        else:
            productdata = productdata.none()
    else:
        productdata = productdata.filter(sub_cat_id=id)

    
    categorydata = category.objects.all()

    for product_item in productdata:
        active_offers = []
        best_discount = 0
        original_price = product_item.product_price

        for offer_detail in product_item.offer_set_product_id.all():
            offerdet = offer_detail.offer_id
            if offerdet.offer_start_date <= date.today() <= offerdet.offer_end_date:
                discount = offerdet.offer_discount
                active_offers.append({
                    'offer_name': offerdet.offer_name,
                    'discount': discount,
                    'start_date': offerdet.offer_start_date,
                    'end_date': offerdet.offer_end_date,
                })
                best_discount = max(best_discount, discount)

        product_item.discounted_price = original_price * (1 - best_discount / 100) if best_discount else None
        product_item.original_price = original_price
        product_item.active_offers = active_offers  

    for pro in productdata:
        reviews = feedback_and_rating.objects.filter(product_id=pro)
        total_review = reviews.count()
        avrage_rating = reviews.aggregate(Avg('rating'))['rating__avg']
        avrage_rating = avrage_rating if avrage_rating is not None else 0 
        full_star = int(avrage_rating)
        half_star = 1 if (avrage_rating - full_star) >= 0.5 else 0
        empty_star = 5 - full_star - half_star

        full_star_list = [True] * full_star
        half_star_list = [True] * half_star
        empty_star_list = [True] * empty_star

        pro.avg_rating = avrage_rating
        pro.total_reviews = total_review
        pro.full_star_list = full_star_list
        pro.half_star_list = half_star_list
        pro.empty_star_list = empty_star_list

    return render(request, 'shop.html', {
        'prodata': productdata,
        'catdata': categorydata,
        'loggedin': loggedin,
        'today': date.today(),
    })

def detail(request, id):
    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        userdet = user.objects.get(useremail=user_email)
        user_name = (userdet.firstname + " " + userdet.lastname).strip()
    else:
        loggedin = False
        user_email = ''
        user_name = ''

    categorydata = category.objects.all()
    productdetailsdata = product.objects.get(product_id=id)
    reviews = feedback_and_rating.objects.filter(product_id=productdetailsdata.product_id)
    for review in reviews:
        review.full_stars = [True] * review.rating
        review.empty_stars = [True] * (5 - review.rating)

    total_review = reviews.count()
    avrage_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0
    full_star = int(avrage_rating)
    half_star = 1 if (avrage_rating - full_star) >= 0.5 else 0
    empty_star = 5 - full_star - half_star
    full_star_list = [True] * full_star
    half_star_list = [True] * half_star
    empty_star_list = [True] * empty_star

    original_price = productdetailsdata.product_price
    active_offers = []
    best_discount = 0
    for offer_detail in productdetailsdata.offer_set_product_id.all():
        offer_item = offer_detail.offer_id
        if offer_item.offer_start_date <= date.today() <= offer_item.offer_end_date:
            discount = offer_item.offer_discount
            active_offers.append({
                'offer_name': offer_item.offer_name,
                'discount': discount,
                'start_date': offer_item.offer_start_date,
                'end_date': offer_item.offer_end_date,
            })
            best_discount = max(best_discount, discount)

    discounted_price = original_price * (1 - best_discount / 100) if best_discount else original_price

    recent_products_same_brand = product.objects.prefetch_related('images').filter(
        brand_id=productdetailsdata.brand_id
    ).exclude(product_id=id).order_by('-product_id')[:4]

    for product_item in recent_products_same_brand:
        active_offers = []
        best_discount = 0
        original_price = product_item.product_price

        for offer_detail in product_item.offer_set_product_id.all():
            offerdet = offer_detail.offer_id
            if offerdet.offer_start_date <= date.today() <= offerdet.offer_end_date:
                discount = offerdet.offer_discount
                active_offers.append({
                    'offer_name': offerdet.offer_name,
                    'discount': discount,
                    'start_date': offerdet.offer_start_date,
                    'end_date': offerdet.offer_end_date,
                })
                best_discount = max(best_discount, discount)

        product_item.discounted_price = original_price * (1 - best_discount / 100) if best_discount else None
        product_item.original_price = original_price
        product_item.active_offers = active_offers

        product_reviews = feedback_and_rating.objects.filter(product_id=product_item.product_id)
        product_item.total_reviews = product_reviews.count()
        product_item.avg_rating = product_reviews.aggregate(Avg('rating'))['rating__avg'] or 0

        full_star = int(product_item.avg_rating)
        half_star = 1 if (product_item.avg_rating - full_star) >= 0.5 else 0
        empty_star = 5 - full_star - half_star

        product_item.full_star_list = [True] * full_star
        product_item.half_star_list = [True] * half_star
        product_item.empty_star_list = [True] * empty_star

    if request.method == 'POST':
        if 'email' not in request.session:
            messages.info(request, "Please log in to leave a review.")
            return redirect('login')

        user_email = request.session['email']
        user_det = user.objects.get(useremail=user_email)
        user_name = user_det.username

        try:
            existing_review = feedback_and_rating.objects.get(username=user_det, product_id=productdetailsdata.product_id)
            existing_review.feedback = request.POST.get('feedback', '')
            existing_review.rating = int(request.POST.get('rating', 0))
            existing_review.date_time = datetime.now()
            existing_review.save()
            messages.success(request, "Your review has been updated!")
        except feedback_and_rating.DoesNotExist:
            addrating = feedback_and_rating()
            addrating.username = user_det
            addrating.product_id = productdetailsdata
            addrating.date_time = datetime.now()
            addrating.feedback = request.POST.get('feedback', '')
            addrating.rating = int(request.POST.get('rating', 0))
            addrating.save()
            messages.success(request, "Thank you for your review!")

        return redirect('detail', id=productdetailsdata.product_id)

    return render(request, 'detail.html', {
        'prodetdata': productdetailsdata,
        'catdata': categorydata,
        'loggedin': loggedin,
        'discounted_price': discounted_price,
        'active_offers': active_offers,
        'reviews': reviews,
        'total_review': total_review,
        'full_star': full_star_list,
        'half_star': half_star_list,
        'empty_star': empty_star_list,
        'recent_products_same_brand': recent_products_same_brand,
        'user_name': user_name,
        'user_email': user_email,
    })


def checkout(request):
    if 'email' not in request.session:
        return redirect('login')  # Redirect to login if the user is not logged in

    user_email = request.session['email']
    
    # Get user details
    try:
        user_det = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('login')
    area = user_det.area_code
    city = area.city_code
    state = city.state_code
    # Fetch cart items for the user
    cart_items = cart.objects.filter(username=user_det)
    products = []
    total_price = Decimal(0)  # Start with a Decimal type for precise calculations
    shipping_cost = Decimal(10)  # Default shipping cost, can be adjusted based on location

    cart_data = []  # To store cart data for session
    for item in cart_items:
        product_obj = item.productid
        quantity = item.qty
        
        discounted_price = product_obj.product_price
        best_discount = 0
        for offer_detail in product_obj.offer_set_product_id.all():
            offer_item = offer_detail.offer_id
            if offer_item.offer_start_date <= date.today() <= offer_item.offer_end_date:
                best_discount = max(best_discount, offer_item.offer_discount)
        
        if best_discount > 0:
            discounted_price = discounted_price * (1 - best_discount / 100)
        
        total_item_price = discounted_price * quantity
        total_price += total_item_price

        products.append({
            'product': product_obj,
            'quantity': quantity,
            'total_item_price': float(total_item_price),  # Convert to float for JSON serialization
            'discounted_price': float(discounted_price),  # Convert to float for JSON serialization
        })

        # Add to cart_data for session
        cart_data.append({
            'username':user_det.username,
            'product_id': product_obj.product_id,
            'quantity': quantity,
            'price': float(discounted_price),  # Convert to float for session
            'total': float(total_item_price),  # Convert to float for session
        })
    
    # Save cart_data and total price to session
    request.session['cart_data'] = cart_data
    request.session['total_price'] = float(total_price)  # Convert to float before saving to session
    request.session['shipping_cost'] = float(shipping_cost)  # Convert to float before saving to session
    request.session.modified = True

    # Razorpay integration
    razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    payment_data = {
        "amount": int((total_price + shipping_cost) * 100),  # Convert to paise
        "currency": "INR",
        "payment_capture": "1"
    }
    razorpay_order = razorpay_client.order.create(data=payment_data)

    # Render the template
    return render(request, 'checkout.html', {
        'loggedin': True,
        'user': user_det,
        'products': products,
        'area':area,
        'city':city,
        'state':state,
        'total_price': float(total_price),  # Convert to float before passing to template
        'shipping_cost': float(shipping_cost),  # Convert to float before passing to template
        'grand_total': float(total_price + shipping_cost),  # Convert to float before passing to template
        'razorpay_order_id': razorpay_order['id'],
        'razorpay_merchant_key': settings.RAZORPAY_KEY_ID,
        'callback_url': request.build_absolute_uri('/payment/callback/'),
    })



from django.shortcuts import render, redirect
from django.http import HttpResponse
from django.utils import timezone
from .models import payment, order, order_det, user, product
import logging

logger = logging.getLogger(__name__)
from django.shortcuts import render
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)
@csrf_exempt
def payment_callback(request):
    if request.method == "POST":
        payment_id = request.POST.get("razorpay_payment_id")
        total_price = safe_decimal(request.session.get('total_price', 0))
        shipping_cost = safe_decimal(request.session.get('shipping_cost', 0))
        user_email = request.session.get('email')

        if not user_email:
            logger.error("Email not found in session.")
            return render(request, 'payment_failure.html', {'message': "Invalid session data. Email not found."})

        try:
            user_instance = user.objects.get(useremail=user_email)
        except user.DoesNotExist:
            logger.error(f"User with email {user_email} does not exist.")
            return render(request, 'payment_failure.html', {'message': "User not found in the database."})

        # Fetch the user's cart items from the database
        user_cart_data = cart.objects.filter(username=user_instance)

        if not user_cart_data:
            logger.error(f"No cart data found for user: {user_instance.username}")
            return render(request, 'payment_failure.html', {'message': "Cart is empty or doesn't belong to the user."})

        # Process payment and create order (example logic)
        try:
            payment_instance = payment.objects.create(
                payment_mode="Razorpay",
                payment_status="Success",
                payment_date=timezone.now().date()
            )

            order_instance = order.objects.create(
                order_id=f"ORD{timezone.now().strftime('%Y%m%d%H%M%S')}",
                username=user_instance,
                payment_id=payment_instance,
                order_date_time=timezone.now(),
                order_amount=total_price + shipping_cost,
            )

            for cart_item in user_cart_data:
                product_instance = cart_item.productid  # Access the product instance (ForeignKey)
                order_det.objects.create(
                    order_id=order_instance,
                    product_id=product_instance,
                    qty=cart_item.qty,
                    price=cart_item.price,
                )

            # Clear session data
            del request.session['cart_data']
            del request.session['total_price']
            del request.session['shipping_cost']
            request.session.modified = True

            # Redirect to payment success page
            return render(request, 'payment_success.html', {
                'order_id': order_instance.order_id,
                'order_date': order_instance.order_date_time,
                'total_amount': order_instance.order_amount
            })

        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return render(request, 'payment_failure.html', {'message': "An unexpected error occurred."})

    return HttpResponse("Payment callback error.")




def verify_payment(payment_id):
    client = razorpay.Client(auth=("rzp_test_lNozv3tjhR00nv", "qmzXXeZn8lJbRoSZrp9gj5h7"))
    try:
        payment = client.payment.fetch(payment_id)
        if payment['status'] == 'captured':
            return True
    except Exception as e:
        logger.error(f"Razorpay verification failed: {str(e)}")
    return False

def login(request):
    if request.method == 'POST':
        try:
            loginuser = user.objects.get(useremail = request.POST['email'])
            if check_password(request.POST['password'], loginuser.password):
                request.session['email'] = loginuser.useremail
                request.session['username'] = loginuser.username
                print(request.session['email'])
                return redirect('index')
            else:
                return render(request,'login.html',{'loginf': "Logging Unsuccessfull..."})
        except:
                return render(request,'login.html',{'reg': "You Have To Register First!!"})
    else:
        return render(request,'login.html')

def signup(request):
    if request.method == 'POST':
        signup = user()
        signup.username = request.POST['username']
        signup.firstname = request.POST['first-name']
        signup.lastname = request.POST['last-name']
        signup.useremail = request.POST['email']
        signup.userphone = request.POST['phone']
        signup.password = make_password(request.POST['password'])
        signup.address = request.POST['address']
        signup.Gender = request.POST['gender']
        signup.is_admin = False
        area_code = request.POST.get('area')  # Get the area code from the form

        if area_code:
            try:
                # Fetch the Area instance from the database using the provided area_code
                areas = area.objects.get(area_code=area_code)
                signup.area_code = areas  # Assign the Area object to the foreign key field
            except area.DoesNotExist:
                # If no Area with the provided area_code exists, show an error
                return render(request, 'signup.html', {'error': 'Invalid area selection.'})
        alreadyuser = user.objects.filter(useremail=request.POST['email'])
        if alreadyuser:
            return render(request, 'signup.html', {'already': 'Already Registered'})
        else:
            request.session['email'] = signup.useremail
            signup.save()
            return redirect('index')
    else:
        states = state.objects.all()
        return render(request, 'signup.html',{'states':states})
    

def load_cities(request):
    state_id = request.GET.get('state_id')
    cities = city.objects.filter(state_code=state_id)
    return JsonResponse(list(cities.values('city_code', 'city_name')), safe=False)

def load_areas(request):
    city_id = request.GET.get('city_id')
    areas = area.objects.filter(city_code=city_id)
    return JsonResponse(list(areas.values('area_code', 'area_name')), safe=False)

def logout(request):
    if 'email' in request.session:
        del request.session['email']
        return redirect('index')

def add_to_cart(request, id):
    if 'email' not in request.session:
        messages.info(request, "Please log in to add items to the cart.")
        return redirect('login')
    
    user_email = request.session['email']
    
    product_item = product.objects.get(product_id = id)
    original_price = product_item.product_price
    best_discount = 0

    for offer_detail in product_item.offer_set_product_id.all():
        offer_item = offer_detail.offer_id
        if offer_item.offer_start_date <= date.today() <= offer_item.offer_end_date:
            best_discount = max(best_discount, offer_item.offer_discount)

    discounted_price = original_price * (1 - best_discount / 100) if best_discount else original_price

    try:
        user_obj = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('login')

    cart_item, created = cart.objects.get_or_create(
        username=user_obj,
        productid=product_item,
        defaults={'price': discounted_price, 'qty': 1}
    )

    if not created:
        cart_item.qty += 1
        cart_item.price = discounted_price  

    cart_item.save()
    messages.success(request, "Item added to cart successfully!")
    return redirect('cart_view')


def cart_view(request):
    categorydata = category.objects.all()
    
    if 'email' not in request.session:
        messages.info(request, "Please log in to view your cart.")
        return redirect('login')
    
    user_email = request.session['email']
    
    try:
        user_obj = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('login')
    
    cart_items = cart.objects.filter(username=user_obj)
    
    products = []
    total_price = 0
    
    for item in cart_items:
        product = item.productid
        quantity = item.qty
        
        best_discount = 0
        discounted_price = product.product_price
        
        for offer_detail in product.offer_set_product_id.all():
            offer_item = offer_detail.offer_id
            if offer_item.offer_start_date <= date.today() <= offer_item.offer_end_date:
                best_discount = max(best_discount, offer_item.offer_discount)
        
        discounted_price = discounted_price * (1 - best_discount / 100) if best_discount else discounted_price
        
        total_item_price = discounted_price * quantity
        total_price += total_item_price
        
        products.append({
            'product': product,
            'quantity': quantity,
            'total_item_price': total_item_price,
            'discounted_price': discounted_price
        })
    
    return render(request, 'cart.html', {
        'products': products,
        'total_price': total_price,
        'loggedin': True,
        'catdata': categorydata
    })

def add_to_wishlist(request, id):
    if 'email' not in request.session:
        messages.info(request, "Please log in to add items to your wishlist.")
        return redirect('login')
    
    user_email = request.session['email']
    
    try:
        product_item = product.objects.get(product_id=id)
    except product.DoesNotExist:
        messages.error(request, "Product not found.")
        return redirect('shop')

    best_discount = 0
    for offer_detail in product_item.offer_set_product_id.all():
        offer_item = offer_detail.offer_id
        if offer_item.offer_start_date <= date.today() <= offer_item.offer_end_date:
            best_discount = max(best_discount, offer_item.offer_discount)

    discounted_price = product_item.product_price * (1 - best_discount / 100) if best_discount else product_item.product_price

    try:
        user_obj = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('login')

    if wishlist.objects.filter(username=user_obj, productid=product_item).exists():
        messages.info(request, "This product is already in your wishlist.")
    else:
        wishlist_item = wishlist(username=user_obj, productid=product_item)
        wishlist_item.save()
        messages.success(request, "Item added to wishlist successfully!")
    
    return redirect('wishlist_view')

def wishlist_view(request):
    categorydata = category.objects.all()
    
    if 'email' not in request.session:
        messages.info(request, "Please log in to view your wishlist.")
        return redirect('login')
    
    user_email = request.session['email']
    
    try:
        user_obj = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('login')
    
    wishlist_items = wishlist.objects.filter(username=user_obj)
    
    products = []
    for item in wishlist_items:
        product = item.productid
        
        best_discount = 0
        for offer_detail in product.offer_set_product_id.all():
            offer_item = offer_detail.offer_id
            if offer_item.offer_start_date <= date.today() <= offer_item.offer_end_date:
                best_discount = max(best_discount, offer_item.offer_discount)

        discounted_price = product.product_price * (1 - best_discount / 100) if best_discount else product.product_price

        products.append({
            'product': product,
            'discounted_price': discounted_price,
        })
    
    return render(request, 'wishlist.html', {'products': products, 'loggedin': True, 'catdata': categorydata})

def remove_from_wishlist(request, id):
    if 'email' not in request.session:
        messages.info(request, "Please log in to remove items from your wishlist.")
        return redirect('login')
    
    user_email = request.session['email']
    try:
        user_obj = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('login')
    try:
        product_item = product.objects.get(product_id=id)
        wishlist_item = wishlist.objects.get(username=user_obj, productid=product_item)
        wishlist_item.delete()
        messages.success(request, "Item removed from wishlist successfully!")
    except (product.DoesNotExist, wishlist.DoesNotExist):
        messages.error(request, "Item not found in your wishlist.")
    
    return redirect('wishlist_view')

def remove_from_cart(request, id):
    if 'email' not in request.session:
        messages.info(request, "Please log in to remove items from your cart.")
        return redirect('login')
    
    user_email = request.session['email']
    
    # Retrieve the user
    try:
        user_obj = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('login')
    
    # Retrieve the product and remove it from cart
    try:
        product_item = product.objects.get(product_id=id)
        cart_item = cart.objects.get(username=user_obj, productid=product_item)
        cart_item.delete()
        messages.success(request, "Item removed from cart successfully!")
    except (product.DoesNotExist, cart.DoesNotExist):
        messages.error(request, "Item not found in your cart.")
    
    return redirect('cart_view')


def load_subcategories(request):
    category_id = request.GET.get('category_id')
    if category_id:
        subcategories = sub_category.objects.filter(cat_name_id=category_id)
        subcategories_list = list(subcategories.values('sub_cat_id', 'sub_cat_name'))
        return JsonResponse({'subcategories': subcategories_list})
    else:
        return JsonResponse({'subcategories': []})

def add_or_edit_product(request, product_id=None):
    categories = category.objects.all()
    subcategories = sub_category.objects.all()
    brands = brand.objects.all()
    offers = offer.objects.all()

    if product_id:
        product_instance = get_object_or_404(product, product_id=product_id)
    else:
        product_instance = None

    if request.method == 'POST':
        try:
            product_id = request.POST.get('product_id', product_instance.product_id if product_instance else None)
            product_name = request.POST.get('product_name')
            sub_cat_id = request.POST.get('sub_cat_id')
            brand_id = request.POST.get('brand_id')
            product_price = request.POST.get('product_price')
            product_description = request.POST.get('product_description')
            quantity_on_hand = request.POST.get('product_quantity_on_hand')

            if not (product_name and sub_cat_id and brand_id and product_price and product_description and quantity_on_hand):
                raise ValueError('Please fill in all required fields.')

            product_price = Decimal(product_price.replace(',', '').replace('$', ''))
            quantity_on_hand = int(quantity_on_hand)

            subcategory = get_object_or_404(sub_category, sub_cat_id=sub_cat_id)
            branddet = get_object_or_404(brand, brand_id=brand_id)

            if product_instance:
                product_instance.product_name = product_name
                product_instance.sub_cat_id = subcategory
                product_instance.brand_id = branddet
                product_instance.product_price = product_price
                product_instance.product_description = product_description
                product_instance.product_quantity_on_hand = quantity_on_hand
                product_instance.save()
            else:
                new_product = product(
                    product_id=product_id,
                    product_name=product_name,
                    sub_cat_id=subcategory,
                    brand_id=branddet,
                    product_price=product_price,
                    product_description=product_description,
                    product_quantity_on_hand=quantity_on_hand
                )
                new_product.save()

            if 'product_images' in request.FILES:
                for image_file in request.FILES.getlist('product_images'):
                    image.objects.create(
                        product_id=new_product if not product_instance else product_instance,
                        image_path=image_file,
                        image_description=request.POST.get('image_description', '')
                    )

            offer_id = request.POST.get('offer')
            if offer_id:
                selected_offer = get_object_or_404(offer, offer_id=offer_id)
                offer_details.objects.create(
                    offer_id=selected_offer,
                    product_id=new_product if not product_instance else product_instance
                )

            return redirect('products')

        except ValueError as ve:
            return render(request, 'add_edit_product.html', {
                'categories': categories,
                'subcategories': subcategories,
                'brands': brands,
                'offers': offers,
                'error': str(ve),
                'product': product_instance
            })
        except Exception as e:
            return render(request, 'add_edit_product.html', {
                'categories': categories,
                'subcategories': subcategories,
                'brands': brands,
                'offers': offers,
                'error': f"Error occurred while adding/updating the product: {str(e)}",
                'product': product_instance
            })

    else:
        return render(request, 'add_edit_product.html', {
            'categories': categories,
            'subcategories': subcategories,
            'brands': brands,
            'offers': offers,
            'product': product_instance
        })

def add_or_edit_offer(request, offer_id=None):
    if offer_id:
        offers = get_object_or_404(offer, offer_id=offer_id)
        form = OfferForm(request.POST or None, request.FILES or None, instance=offers)
    else:
        offers=None
        form = OfferForm(request.POST or None, request.FILES or None)

    if form.is_valid():
        form.save()
        return redirect('offers') 

    return render(request, 'add_edit_offer.html', {'form': form, 'offer_id': offer_id, 'offer': offers})

def add_or_edit_brand(request, brand_id=None):
    if brand_id:
        brands = get_object_or_404(brand, brand_id=brand_id)
        form = BrandForm(request.POST or None, request.FILES or None, instance=brands)
    else:
        brands = None
        form = BrandForm(request.POST or None, request.FILES or None)

    if form.is_valid():
        form.save()
        return redirect('brands')

    return render(request, 'add_edit_brand.html', {
        'form': form,
        'brand_id': brand_id,
        'brand': brands,
    })

def add_or_edit_subcategory(request, subcategory_id=None):
    categories = category.objects.all()

    if subcategory_id:
        subcategory = get_object_or_404(sub_category, sub_cat_id=subcategory_id)
        form = SubCategoryForm(request.POST or None, request.FILES or None, instance=subcategory)
    else:
        subcategory=None
        form = SubCategoryForm(request.POST or None, request.FILES or None)

    if form.is_valid():
        form.save()
        return redirect('subcategories')

    return render(request, 'add_edit_subcategory.html', {
        'form': form,
        'subcategory_id': subcategory_id,
        'subcategory': subcategory if subcategory_id else None,
        'categories': categories,
    })

def add_or_edit_category(request, category_id=None):
    if category_id:
        categories = get_object_or_404(category, cat_id=category_id)
        form = CategoryForm(request.POST or None, request.FILES or None, instance=categories)
    else:
        categories=None
        form = CategoryForm(request.POST or None, request.FILES or None)

    if form.is_valid():
        form.save()
        return redirect('categories')

    return render(request, 'add_edit_category.html', {
        'form': form,
        'category_id': category_id,
        'category': categories if category_id else None,
    })

def product_list(request):
    products = product.objects.all()
    return render(request, 'product_list.html', {'products': products})

def offer_list(request):
    offers = offer.objects.all()  
    return render(request, 'offer_list.html', {'offers': offers})

def brand_list(request):
    brands = brand.objects.all()  
    return render(request, 'brand_list.html', {'brands': brands})

def category_list(request):
    categories = category.objects.all()  
    return render(request, 'category_list.html', {'categories': categories})

def subcategory_list(request):
    subcategories = sub_category.objects.all()  
    return render(request, 'subcategory_list.html', {'subcategories': subcategories})

def delete_product(request, category_id):
    products = get_object_or_404(product, pk=category_id)
    products.delete()
    return redirect('products')  

def delete_offer(request, offer_id):
    offers = get_object_or_404(offer, offer_id=offer_id)
    offers.delete()
    return redirect('offers')

def delete_brand(request, brand_id):
    brands = get_object_or_404(brand, brand_id=brand_id)
    brands.delete()
    return redirect('brands')  

def delete_category(request, category_id):
    categories = get_object_or_404(category, pk=category_id)
    categories.delete()
    return redirect('categories')  

def delete_subcategory(request, subcategory_id):
    subcategory = get_object_or_404(sub_category, pk=subcategory_id)
    subcategory.delete()
    return redirect('subcategories')  

def admin_dashboard(request):
    total_products = product.objects.count()
    # total_orders = order.objects.count()
    total_categories = category.objects.count()
    total_users = user.objects.count()
    total_orders = order.objects.count()

    # Get recent orders
    recent_orders = order.objects.order_by('-order_id')[:5]

    # Pass data to the template
    context = {
        'total_products': total_products,
        'total_orders': total_orders,
        'total_categories': total_categories,
        'total_users': total_users,
        'recent_orders': recent_orders,
    }

    return render(request, 'admin_dashboard.html', context)


def order_history(request):
    if 'email' in request.session:
        loggedin = True
    else:
        loggedin = False

    

    if 'email' not in request.session:
        messages.info(request, "Please log in to view your orders.")
        return redirect('login')
    
    categorydata = category.objects.all()
    user_email = request.session.get('email')
   

    # Get the user based on the email
    users = user.objects.get(useremail=user_email)

    # Get all orders for this user
    orders = order.objects.filter(username=users).order_by('-order_date_time')

    # Render the order history template with the orders
    return render(request, 'order_history.html', {'orders': orders,'loggedin':loggedin,'catdata':categorydata})


def order_detail(request, order_id):
    if 'email' in request.session:
        loggedin = True
    else:
        loggedin = False
    categorydata = category.objects.all()

    if 'email' not in request.session:
        messages.info(request, "Please log in to view your orders.")
        return redirect('login')

    # Get the order based on the provided order_id and ensure it belongs to the logged-in user
    user_email = request.session.get('email')
    users = user.objects.get(useremail=user_email)
    
    # Fetch the specific order or return a 404 if not found or doesn't belong to the user
    orders = get_object_or_404(order, order_id=order_id, username=users)
    
    # Fetch the order details (items)
    order_items = orders.order_det_set.all()
    
    # Render the order details template
    return render(request, 'order_details.html', {'order': orders, 'order_items': order_items,'loggedin':loggedin,'catdata':categorydata})

from decimal import Decimal, InvalidOperation

def safe_decimal(value):
    try:
        return Decimal(value)
    except InvalidOperation:
        return Decimal('0.00')  # default value in case of error

def order_list(request):
    # Fetch all orders from the database
    orders = order.objects.all().order_by('-order_date_time')  # Sort by order date, descending
    
    # Pass orders to the template
    return render(request, 'order_list.html', {'orders': orders})

def view_order(request, order_id):
    # Fetch the order and its details using the order_id
    order_instance = get_object_or_404(order, order_id=order_id)
    
    # Fetch the order details (order items)
    order_details = order_det.objects.filter(order_id=order_instance)

    # Pass the order and order details to the template
    return render(request, 'view_order.html', {
        'order': order_instance,
        'order_details': order_details
    })

def edit_order(request, order_id):
    order_instance = get_object_or_404(order, order_id=order_id)

    if request.method == 'POST':
        form = OrderEditForm(request.POST, instance=order_instance)
        if form.is_valid():
            form.save()  # Save the updated order details
            return redirect('order_list')  # Redirect to the order list after editing
    else:
        form = OrderEditForm(instance=order_instance)

    return render(request, 'edit_order.html', {'form': form, 'order': order_instance})

def delete_order(request, order_id):
    try:
        # Fetch the order by its ID
        orders = get_object_or_404(order, order_id=order_id)
        
        # Optionally: you could check if the order is already canceled or in a specific status
        if orders.is_cancel:
            messages.error(request, "This order has already been canceled and cannot be deleted.")
            return redirect('order_list')

        # Delete the order
        orders.delete()

        # Display a success message
        messages.success(request, f"Order {order_id} has been deleted successfully.")
        return redirect('order_list')  # Redirect to the order list view after deletion

    except order.DoesNotExist:
        raise Http404("Order not found.")
    
def help(request):
    if 'email' in request.session:
        loggedin = True
        
    else:
        loggedin = False
    categorydata = category.objects.all()

    return render(request,"help.html",{'loggedin':loggedin,'catdata':categorydata})

def faqs(request):

    if 'email' in request.session:
        loggedin = True
        
    else:
        loggedin = False
    categorydata = category.objects.all()

    return render(request,"faqs.html",{'loggedin':loggedin,'catdata':categorydata})

def aboutus(request):

    if 'email' in request.session:
        loggedin = True
        
    else:
        loggedin = False
    categorydata = category.objects.all()

    return render(request,"about-us.html",{'loggedin':loggedin,'catdata':categorydata})