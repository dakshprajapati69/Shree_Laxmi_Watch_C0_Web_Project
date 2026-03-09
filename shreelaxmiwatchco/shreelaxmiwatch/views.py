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
import json
import random
import string
from django.core.mail import send_mail
from django.contrib import messages
logger = logging.getLogger(__name__)
from django.views.generic import TemplateView

from django.db.models import Avg, Count


def user_login(request):
    if request.method == 'POST':
        try:
            loginuser = user.objects.get(useremail = request.POST['email'])
            if check_password(request.POST['password'], loginuser.password):
                request.session['email'] = loginuser.useremail
                request.session['username'] = loginuser.username
                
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


def index(request):
   
    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        usernames = users.firstname + " " + users.lastname
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
    else:
        loggedin = False
        wishlist_count = 0
        cart_count = 0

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
        'wishlist_count': wishlist_count,
        'cart_count': cart_count,
        # 'username':usernames or None
    })

    
def contact(request):
    if 'email' in request.session:
        categorydata = category.objects.all()
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        usernames = users.firstname + " " + users.lastname
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
        return render(request,'contact.html',{'catdata':categorydata,'loggedin':True,'wishlist_count': wishlist_count,
        'cart_count': cart_count,
        # 'username':usernames
        })
    else:
        categorydata = category.objects.all()
        wishlist_count = 0
        cart_count = 0
        return render(request,'contact.html',{'catdata':categorydata,'wishlist_count': wishlist_count,
        'cart_count': cart_count,})

from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

def shop(request, id=None, filter_type=None):
    # Check if user is logged in
    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        usernames = users.firstname + " " + users.lastname
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
    else:
        loggedin = False
        wishlist_count = 0
        cart_count = 0

    # Fetch products and related data
    productdata = product.objects.prefetch_related('images', 'offer_set_product_id')

    # Apply filters based on filter_type (category, brand, etc.)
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
    elif filter_type == 'subcategory':
        productdata = productdata.filter(sub_cat_id=id)

    # Sorting logic based on query parameter
    sort_type = request.GET.get('sort', None)

    # Sort by Latest: Using product_id as a proxy for created_at
    if sort_type == 'latest':
        productdata = productdata.order_by('-product_id')

    # Sort by Popularity: Counting how many times a product is in cart or wishlist
    elif sort_type == 'popularity':
        productdata = productdata.annotate(
            cart_count=Count('cart'),
            wishlist_count=Count('wishlist')
        ).order_by('-cart_count', '-wishlist_count')

    # Sort by Best Rating: Using average rating
    elif sort_type == 'best_rating':
        productdata = productdata.annotate(avg_rating=Avg('feedback_and_rating__rating')).order_by('-avg_rating')

    # Apply price range filter if present
    min_price = request.GET.get('min_price', None)
    max_price = request.GET.get('max_price', None)

    if min_price and max_price:
        productdata = productdata.filter(product_price__gte=min_price, product_price__lte=max_price)
    elif min_price:
        productdata = productdata.filter(product_price__gte=min_price)
    elif max_price:
        productdata = productdata.filter(product_price__lte=max_price)

    # Count products in each price range (same as your original code)
    price_ranges = {
        "0-1000": productdata.filter(product_price__lte=1000).count(),
        "1000-2000": productdata.filter(product_price__gte=1000, product_price__lte=2000).count(),
        "2000-3000": productdata.filter(product_price__gte=2000, product_price__lte=3000).count(),
        "3000-4000": productdata.filter(product_price__gte=3000, product_price__lte=4000).count(),
        "4000-5000": productdata.filter(product_price__gte=4000, product_price__lte=5000).count(),
        "5000+": productdata.filter(product_price__gte=5000).count(),
    }

    # Get the number of products to show
    show_count = int(request.GET.get('show', 10))  # Default to 10

    # Slice the queryset after all filtering
    # Set how many products to show per page
    per_page = int(request.GET.get('show', 12))  # Default to 12 per page

    # Setup pagination
    paginator = Paginator(productdata, per_page)
    page_number = request.GET.get('page')
    try:
        productdata = paginator.page(page_number)
    except PageNotAnInteger:
        productdata = paginator.page(1)
    except EmptyPage:
        productdata = paginator.page(paginator.num_pages)

    # Get all categories and related data
    categorydata = category.objects.all()
    dial_colors = ['Black', 'White', 'Blue', 'Green', 'Gold', 'Silver', 'Brown']
    belt_colors = ['Black', 'Brown', 'White', 'Blue', 'Green', 'Gold', 'Silver']

    # Process each product to apply offers and calculate ratings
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

    # Calculate reviews and ratings for each product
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

        

    # Render the shop page with price range data and other context
    return render(request, 'shop.html', {
        'prodata': productdata,
        'catdata': categorydata,
        'loggedin': loggedin,
        'today': date.today(),
        'wishlist_count': wishlist_count,
        'cart_count': cart_count,
        'price_ranges': price_ranges, 
        'dial_colors': dial_colors,
        'belt_colors': belt_colors,
        # 'username':usernames  # Pass price range counts to template
    })



def detail(request, id):
    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        userdet = user.objects.get(useremail=user_email)
        user_name = (userdet.firstname + " " + userdet.lastname).strip()
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
        usernames = userdet.firstname + " " + userdet.lastname
    else:
        loggedin = False
        user_email = ''
        user_name = ''
        wishlist_count = 0
        cart_count = 0


    categorydata = category.objects.all()
    productdetailsdata = product.objects.get(product_id=id)
    productmaxqty = productdetailsdata.product_quantity_on_hand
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
            return redirect('user_login')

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
        'wishlist_count': wishlist_count,
        'cart_count': cart_count,
        'productmaxqty':productmaxqty,
        # 'username':usernames
    })


def checkout(request):
    if 'email' not in request.session:
        return redirect('user_login')  # Redirect to login if the user is not logged in
    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        usernames = users.firstname + " " + users.lastname
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
    else:
        loggedin = False
        wishlist_count = 0
        cart_count = 0

    user_email = request.session['email']
    categorydata = category.objects.all()
    
    # Get user details
    try:
        user_det = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('user_login')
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
        textprice =float(total_price) + ( float(total_price) * 0.18)
        print(textprice)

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
    request.session['total_price'] = float(textprice)  # Convert to float before saving to session
    request.session['shipping_cost'] = float(shipping_cost)  # Convert to float before saving to session
    request.session.modified = True

    # Razorpay integration
    razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    payment_data = {
        "amount": int((textprice + float(shipping_cost)) * 100),  # Convert to paise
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
        'total_price': float(textprice),  # Convert to float before passing to template
        'shipping_cost': float(shipping_cost),  # Convert to float before passing to template
        'grand_total': float(textprice + float(shipping_cost)),  # Convert to float before passing to template
        'razorpay_order_id': razorpay_order['id'],
        'razorpay_merchant_key': settings.RAZORPAY_KEY_ID,
        'callback_url': request.build_absolute_uri('/payment/callback/'),
        'catdata': categorydata,
        'loggedin': loggedin,
        'wishlist_count': wishlist_count,
        'cart_count': cart_count,
        # 'username':usernames
       
    })

from django.core.mail import send_mail
from django.conf import settings

@csrf_exempt
def payment_callback(request):
    if request.method == "POST":
        payment_id = request.POST.get("razorpay_payment_id")
        total_price = safe_decimal(request.session.get('total_price', 0))
        shipping_cost = safe_decimal(request.session.get('shipping_cost', 0))
        user_email = request.session.get('email')
        print(user_email)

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
                delivery_status = 'Pending'
            )

            order_details = []
            for cart_item in user_cart_data:
                product_instance = cart_item.productid  # Access the product instance (ForeignKey)
                order_det.objects.create(
                    order_id=order_instance,
                    product_id=product_instance,
                    qty=cart_item.qty,
                    price=cart_item.price,
                )
                product_instance.product_quantity_on_hand -= cart_item.qty
                product_instance.save()
                # Add product details to the email content
                order_details.append(f"{product_instance.product_name} (Qty: {cart_item.qty}) - ₹{cart_item.price * cart_item.qty}")

            
            # Clear session data
            del request.session['cart_data']
            del request.session['total_price']
            del request.session['shipping_cost']
            request.session.modified = True

            user_cart_data.delete()

            # Prepare email content with product details
            subject = 'Order Confirmation - Your Order at Shree Laxmi Watch Co.'
            message = f"Dear {user_instance.username},\n\nYour order has been successfully placed. Your order ID is {order_instance.order_id}.\n\n" \
                      f"Products in your order:\n" + "\n".join(order_details) + \
                      f"\n\nTotal amount: ₹{order_instance.order_amount}\n\nThank you for shopping with us!"
            from_email = settings.EMAIL_HOST_USER  # Ensure this is set in your settings.py
            recipient_list = [user_email]

            # Send the email
            send_mail(subject, message, from_email, recipient_list)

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
        return redirect('user_login')
    
    user_email = request.session['email']
    
    # Get product details
    try:
        product_item = product.objects.get(product_id=id)
    except product.DoesNotExist:
        messages.error(request, "Product not found.")
        return redirect('home')
    
    original_price = product_item.product_price
    best_discount = 0

    for offer_detail in product_item.offer_set_product_id.all():
        offer_item = offer_detail.offer_id
        if offer_item.offer_start_date <= date.today() <= offer_item.offer_end_date:
            best_discount = max(best_discount, offer_item.offer_discount)

    discounted_price = original_price * (1 - best_discount / 100) if best_discount else original_price

    # Get the quantity from the form (with validation)
    qty = int(request.POST.get('qty', 1))
    print(qty)
    
    # Validate the quantity against available stock
    if qty > product_item.product_quantity_on_hand:
        messages.error(request, f"Cannot add more than {product_item.product_quantity_on_hand} items to the cart.")
        return redirect('detail', id=id)

    try:
        user_obj = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('user_login')

    # Check if the item already exists in the cart
    cart_item, created = cart.objects.get_or_create(
        username=user_obj,
        productid=product_item,
        defaults={'price': discounted_price, 'qty': qty}
    )

    if not created:
        # Check if the current quantity in the cart plus the requested quantity exceeds available stock
        total_qty = cart_item.qty + qty
        if total_qty > product_item.product_quantity_on_hand:
            messages.error(request, f"Not enough stock available. Only {product_item.product_quantity_on_hand - cart_item.qty} more can be added.")
            return redirect('detail', id=id)

        # If not exceeding stock, update the cart
        cart_item.qty += qty
        cart_item.price = discounted_price  

    cart_item.save()
    messages.success(request, f"{qty} items added to cart successfully!")
    return redirect('cart_view')

def cart_view(request):
    categorydata = category.objects.all()
    
    if 'email' not in request.session:
        messages.info(request, "Please log in to view your cart.")
        return redirect('user_login')
    
    user_email = request.session['email']
    
    try:
        user_obj = user.objects.get(useremail=user_email)
        users = user.objects.get(useremail=user_email)
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
        usernames = users.firstname + " " + users.lastname
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('user_login')
    
    cart_items = cart.objects.filter(username=user_obj)
    
    products = []
    total_price = 0
    textprice = 0  # Initialize textprice to avoid UnboundLocalError
    grandtotal = 0  # Initialize grandtotal to avoid UnboundLocalError
    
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
        textprice = float(total_price) * 0.18  # Update textprice inside the loop
        
        grandtotal = float(total_price) + float(textprice)  # Update grandtotal inside the loop
        
        products.append({
            'product': product,
            'quantity': quantity,
            'total_item_price': total_item_price,
            'discounted_price': discounted_price,
        })
    
    return render(request, 'cart.html', {
        'products': products,
        'total_price': total_price,
        'loggedin': True,
        'catdata': categorydata,
        'wishlist_count': wishlist_count,
        'cart_count': cart_count,
        'textprice': textprice,  # Pass the value for textprice
        'grandtotal': grandtotal,  # Pass the value for grandtotal
        # 'username': usernames
    })


def add_to_wishlist(request, id):
    if 'email' not in request.session:
        messages.info(request, "Please log in to add items to your wishlist.")
        return redirect('user_login')
    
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
        return redirect('user_login')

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
        return redirect('user_login')
    
    user_email = request.session['email']
    
    try:
        user_obj = user.objects.get(useremail=user_email)
        users = user.objects.get(useremail=user_email)
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
        usernames = users.firstname + " " + users.lastname
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('user_login')
    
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
            'wishlist_count': wishlist_count,
            'cart_count': cart_count,
        })
    
    return render(request, 'wishlist.html', {'products': products, 'loggedin': True, 'catdata': categorydata,
        'wishlist_count': wishlist_count,
        'cart_count': cart_count,
        # 'username':usernames
        })

def remove_from_wishlist(request, id):
    if 'email' not in request.session:
        messages.info(request, "Please log in to remove items from your wishlist.")
        return redirect('user_login')
    
    user_email = request.session['email']
    try:
        user_obj = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('user_login')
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
        return redirect('user_login')
    
    user_email = request.session['email']
    
    # Retrieve the user
    try:
        user_obj = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, "User not found.")
        return redirect('user_login')
    
    # Retrieve the product and remove it from cart
    try:
        product_item = product.objects.get(product_id=id)
        cart_item = cart.objects.get(username=user_obj, productid=product_item)
        cart_item.delete()
        messages.success(request, "Item removed from cart successfully!")
    except (product.DoesNotExist, cart.DoesNotExist):
        messages.error(request, "Item not found in your cart.")
    
    return redirect('cart_view')

from django.shortcuts import render, redirect
from django.contrib import messages
from django.shortcuts import render, redirect
from django.http import JsonResponse
 # Assuming you have User model to manage users
from django.contrib import messages

def update_cart_quantity(request, product_id):
    if 'email' not in request.session:
        return redirect('user_login')  # Redirect if user is not logged in

    user_email = request.session['email']
    
    # Get the user instance based on the email stored in the session
    try:
        user_instance = user.objects.get(useremail=user_email)
    except user.DoesNotExist:
        messages.error(request, 'User not found.')
        return redirect('user_login')  # Redirect to login if user is not found

    # Try to fetch the cart item associated with the user and product
    try:
        cart_item = cart.objects.get(username=user_instance, productid=product_id)
        product_instance = cart_item.productid
    except cart.DoesNotExist:
        messages.error(request, 'Item not found in your cart.')
        return redirect('cart')  # Redirect to cart if item not found

    # Determine the action (increase or decrease quantity) and the current quantity
    action = request.POST.get('action')
    quantity = int(request.POST.get('quantity'))

    if action == 'plus':
        # Increase the quantity by 1
        if quantity < product_instance.product_quantity_on_hand:
            cart_item.qty += 1
        else:
            messages.error(request, 'Maximum quantity reached.')
    elif action == 'minus' and quantity > 1:
        # Decrease the quantity by 1
        cart_item.qty -= 1
    else:
        messages.error(request, 'Quantity cannot be less than 1.')

    # Recalculate the total price based on the new quantity
    cart_item.price = product_instance.product_price * cart_item.qty
    cart_item.save()

    # Redirect back to the cart page
    return redirect('cart_view')

def load_subcategories(request):
    category_id = request.GET.get('category_id')
    if category_id:
        subcategories = sub_category.objects.filter(cat_name_id=category_id)
        subcategories_list = list(subcategories.values('sub_cat_id', 'sub_cat_name'))
        return JsonResponse({'subcategories': subcategories_list})
    else:
        return JsonResponse({'subcategories': []})

from django.core.exceptions import ValidationError
from .models import product as Product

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
            product_name = request.POST.get('product_name')
            sub_cat_id = request.POST.get('sub_cat_id')
            brand_id = request.POST.get('brand_id')
            product_price = request.POST.get('product_price')
            product_description = request.POST.get('product_description')
            quantity_on_hand = request.POST.get('product_quantity_on_hand')
            watch_dial_color = request.POST.get('watch_dial_color')
            watch_belt_color = request.POST.get('watch_belt_color')

            if not (product_name and sub_cat_id and brand_id and product_price and product_description and quantity_on_hand):
                raise ValueError('Please fill in all required fields.')

            # Check if product name already exists (case insensitive)
            existing_product = product.objects.filter(product_name__iexact=product_name).first()
            if existing_product and (not product_instance or existing_product.product_id != product_instance.product_id):
                raise ValidationError('Product with this name already exists.')

            product_price = Decimal(product_price.replace(',', '').replace('$', ''))
            quantity_on_hand = int(quantity_on_hand)

            subcategory = get_object_or_404(sub_category, sub_cat_id=sub_cat_id)
            branddet = get_object_or_404(brand, brand_id=brand_id)

            if product_instance:
                # If editing an existing product
                product_instance.product_name = product_name
                product_instance.sub_cat_id = subcategory
                product_instance.brand_id = branddet
                product_instance.product_price = product_price
                product_instance.product_description = product_description
                product_instance.product_quantity_on_hand = quantity_on_hand
                product_instance.watch_dial_color = watch_dial_color
                product_instance.watch_belt_color = watch_belt_color
                product_instance.save()

                offer_id = request.POST.get('offer')
                if offer_id:
                    selected_offer = get_object_or_404(offer, offer_id=offer_id)
                    # Check if an offer already exists for this product
                    existing_offer = offer_details.objects.filter(product_id=product_instance).first()
                    if existing_offer:
                        existing_offer.offer_id = selected_offer
                        existing_offer.save()
                    else:
                        offer_details.objects.create(
                            offer_id=selected_offer,
                            
                            product_id=product_instance
                        )


                # Redirect to the product list page after saving the changes
                return redirect('products')  # Redirecting to product list page

            else:
                # Creating a new product
                new_product = product(
                    product_name=product_name,
                    sub_cat_id=subcategory,
                    brand_id=branddet,
                    product_price=product_price,
                    product_description=product_description,
                    product_quantity_on_hand=quantity_on_hand,
                    watch_dial_color=watch_dial_color,
                    watch_belt_color=watch_belt_color,
                )
                new_product.save()

                # Handle image saving here
                if 'product_images' in request.FILES:
                    for image_file in request.FILES.getlist('product_images'):
                        image.objects.create(
                            product_id=new_product,
                            image_path=image_file,
                            image_description=request.POST.get('image_description', '')
                        )

                # Handle offer saving
                offer_id = request.POST.get('offer')
                if offer_id:
                    selected_offer = get_object_or_404(offer, offer_id=offer_id)
                    offer_details.objects.create(
                        offer_id=selected_offer,
                        product_id=new_product
                    )
                    print(selected_offer)

                # Redirect to the product list page after saving the new product
                return redirect('products')  # Redirecting to product list page

        except ValidationError as ve:
            return render(request, 'add_edit_product.html', {
                'categories': categories,
                'subcategories': subcategories,
                'brands': brands,
                'offers': offers,
                'error': str(ve),
                'product': product_instance
            })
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
            'product': product_instance,
            'pro': Product,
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
# views.py
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.contrib import messages

def admin_login(request):
    if request.user.is_authenticated:
        return redirect('admin_dashboard') 
    
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        # Authenticate user by email
        try:
            user = User.objects.get(email=email)
            user = authenticate(request, username=user.username, password=password)

            if user is not None:
                # Log the user in
                login(request, user)
                return redirect('admin_dashboard')  # Redirect to home or dashboard after login
            else:
                # Invalid credentials
                messages.error(request, 'Invalid email or password')
                return redirect('admin_login')

        except User.DoesNotExist:
            messages.error(request, 'No user found with this email')
            return redirect('admin_login')

    return render(request, 'admin_login.html')


def admin_logout(request):
    logout(request) 
    request.session.flush() # Log out the current user and clear the session
    messages.success(request, "You have been logged out successfully.")
    return redirect('admin_login')  # Redirect to the login page

from django.http import HttpResponse

def no_cache(response):
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0'
    response['Pragma'] = 'no-cache'
    return response


from django.contrib.auth.decorators import login_required

from django.shortcuts import render
from django.db.models import Sum, F
from .models import order_det
from django.shortcuts import render
from django.db.models import Sum, F
from django.http import JsonResponse
import json

@login_required(login_url='admin_login')
def admin_dashboard(request):
    if not request.user.is_authenticated:
        return redirect('admin_login')
    
    if not request.user.is_superuser:
        return redirect('admin_login')  # Ensure only superusers can access the dashboard

    # Get statistics from your models
    total_products = product.objects.count()
    total_users = user.objects.count()
    total_orders = order.objects.count()

    # Get recent orders (for table)
    recent_orders = order.objects.order_by('-order_id')[:10]
    all_orders = order.objects.all()

    # Calculate Total Sales (based on order_det)
    total_sales = order_det.objects.aggregate(
        total_sales=Sum(F('qty') * F('price'))
    )['total_sales'] or 0

    # Dynamically get top products and their sales
    top_products = []
    top_products_sales = []
    
    # Get the top 5 products based on sales from the order_det table
    for prod in product.objects.all():
        total_sales_for_product = order_det.objects.filter(product_id=prod).aggregate(
            total_sales=Sum(F('qty') * F('price'))
        )['total_sales'] or 0
        top_products.append(prod.product_name)
        top_products_sales.append(total_sales_for_product)


    # Calculate total revenue by payment method (Online and COD)
    payment_methods = ['Razorpay', 'Cash on Delivery']
    revenue_by_payment_method = []

    # Online revenue (assuming Razorpay is part of Online payment)
    online_revenue = order.objects.filter(payment_id__payment_mode='Razorpay').aggregate(
        total_revenue=Sum('order_amount')
    )['total_revenue'] or 0

    # COD revenue
    cod_revenue = order.objects.filter(payment_id__payment_mode='Cash on Delivery').aggregate(
        total_revenue=Sum('order_amount')
    )['total_revenue'] or 0

    # Add the values to the list
    revenue_by_payment_method = [online_revenue, cod_revenue]
    print(payment_methods)
    print(revenue_by_payment_method)

    payment_methods_json = json.dumps(payment_methods)
    revenue_by_payment_method_json = json.dumps(revenue_by_payment_method)
    # Pass data to template
    context = {
        'total_products': total_products,
        'total_orders': total_orders,
        'total_users': total_users,
        'recent_orders': recent_orders,
        'total_sales_inr': total_sales,
        'top_products': json.dumps(top_products),  # Passing dynamic products data as JSON
        'top_products_sales': json.dumps(top_products_sales),
        'payment_methods_json': payment_methods_json,
        'revenue_by_payment_method_json': revenue_by_payment_method_json, # Passing dynamic sales data as JSON
    }

    response = render(request, 'admin_dashboard.html', context)
    return no_cache(response)


def order_history(request):
    if 'email' in request.session:
        loggedin = True
    else:
        loggedin = False

    

    if 'email' not in request.session:
        messages.info(request, "Please log in to view your orders.")
        return redirect('user_login')
    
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
        return redirect('user_login')

    # Get the user from the session
    user_email = request.session.get('email')
    users = user.objects.get(useremail=user_email)
    
    # Fetch the specific order or return a 404 if not found or doesn't belong to the user
    orders = get_object_or_404(order, order_id=order_id, username=users)
    
    # Fetch the order details (items) and their images
    order_items = orders.order_det_set.all()

    # Include images for each product in the order details
    for item in order_items:
        product_images = item.product_id.images.all()  # Fetch the images for each product
        item.product_images = product_images  # Add images to the item (for template usage)
    
    # Render the order details template
    return render(request, 'order_details.html', {'order': orders, 'order_items': order_items, 'loggedin': loggedin, 'catdata': categorydata})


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
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
    else:
        loggedin = False
        wishlist_count = 0
        cart_count = 0

    categorydata = category.objects.all()

    return render(request,"help.html",{'loggedin':loggedin,'catdata':categorydata,'wishlist_count': wishlist_count,
        'cart_count': cart_count,})

def faqs(request):

    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        usernames = users.firstname + " " + users.lastname
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
    else:
        loggedin = False
        wishlist_count = 0
        cart_count = 0

    categorydata = category.objects.all()
        


    return render(request,"faqs.html",{'loggedin':loggedin,'catdata':categorydata,'wishlist_count': wishlist_count,
        'cart_count': cart_count,})

def aboutus(request):

    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
    else:
        loggedin = False
        wishlist_count = 0
        cart_count = 0

    categorydata = category.objects.all()
       
    return render(request,"about-us.html",{'loggedin':loggedin,'catdata':categorydata,'wishlist_count': wishlist_count,
        'cart_count': cart_count,})



from django.http import JsonResponse
import json
from datetime import date
from .models import product
from django.http import JsonResponse
import json
from datetime import date
from .models import product
import logging

logger = logging.getLogger(__name__)
@csrf_exempt
def filter_products(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            selected_prices = data.get("prices", [])
            selected_dial_colors = data.get("dial_colors", [])  # Separate filter for dial color
            selected_belt_colors = data.get("belt_colors", [])  # Separate filter for belt color

            # Start with all products
            products = product.objects.all()

            # Filter by price range
            if "all" not in selected_prices and selected_prices:
                price_filters = []
                for price_range in selected_prices:
                    # Handle the case where price is in the format '5000+'
                    if price_range.endswith('+'):
                        min_price = int(price_range[:-1])  # Remove the '+' and convert to integer
                        price_filters.append((min_price, None))  # No max price
                    elif '-' in price_range:
                        # If it's a range like '1000-5000'
                        min_price, max_price = map(int, price_range.split("-"))
                        price_filters.append((min_price, max_price))
                    else:
                        # Handle a single price case
                        min_price = int(price_range)
                        price_filters.append((min_price, min_price))  # Single value, use as both min and max

                filtered_products = product.objects.none()
                for min_price, max_price in price_filters:
                    if max_price is None:
                        filtered_products |= product.objects.filter(product_price__gte=min_price)
                    else:
                        filtered_products |= product.objects.filter(
                            product_price__gte=min_price, product_price__lte=max_price
                        )
                products = filtered_products

            # Filter by dial color
            if "all" not in selected_dial_colors and selected_dial_colors:
                products = products.filter(watch_dial_color__in=selected_dial_colors)

            # Filter by belt color
            if "all" not in selected_belt_colors and selected_belt_colors:
                products = products.filter(watch_belt_color__in=selected_belt_colors)

            product_data = []
            for p in products:
                original_price = p.product_price
                best_discount = 0
                discounted_price = original_price

                # Get offers related to the current product
                offer_details = p.offer_set_product_id.all()

                for offer_detail in offer_details:
                    offer_item = offer_detail.offer_id
                    if offer_item.offer_start_date <= date.today() <= offer_item.offer_end_date:
                        best_discount = max(best_discount, offer_item.offer_discount)

                if best_discount:
                    discounted_price = original_price * (1 - best_discount / 100)

                # Fetch reviews and ratings for the product
                reviews = feedback_and_rating.objects.filter(product_id=p)
                total_review = reviews.count()
                average_rating = reviews.aggregate(Avg('rating'))['rating__avg'] or 0

                full_star = int(average_rating)
                half_star = 1 if (average_rating - full_star) >= 0.5 else 0
                empty_star = 5 - full_star - half_star

                product_data.append({
                    "product_id": p.product_id,
                    "product_name": p.product_name,
                    "product_price": original_price,
                    "discounted_price": discounted_price if best_discount else None,
                    "image_url": p.images.first().image_path.url if p.images.exists() else "/static/images/default.jpg",
                    "avg_rating": average_rating,
                    "total_reviews": total_review,
                    "full_star_list": [True] * full_star,
                    "half_star_list": [True] * half_star,
                    "empty_star_list": [True] * empty_star,
                })

            return JsonResponse({"products": product_data}, status=200)

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON format: {e}")
            return JsonResponse({"error": "Invalid JSON format"}, status=400)

        except Exception as e:
            logger.error(f"Error processing request: {e}")
            return JsonResponse({"error": str(e)}, status=400)

    return JsonResponse({"error": "Invalid request method, only POST is allowed"}, status=400)

def profile(request):
    # Check if the user is logged in by verifying 'email' in the session
    if 'email' not in request.session:
        messages.info(request, "Please log in to view your profile.")
        return redirect('user_login')
    
    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
    else:
        loggedin = False
        wishlist_count = 0
        cart_count = 0
    
    user_email = request.session['email']
    user_instance = user.objects.get(useremail=user_email)  # Find user by email
    categorydata = category.objects.all()

    # Handle profile update
    if request.method == 'POST':
        user_instance.firstname = request.POST.get('firstname', user_instance.firstname)
        user_instance.lastname = request.POST.get('lastname', user_instance.lastname)
        user_instance.useremail = request.POST.get('useremail', user_instance.useremail)
        user_instance.userphone = request.POST.get('userphone', user_instance.userphone)
        user_instance.address = request.POST.get('address', user_instance.address)
        user_instance.save()
        
        messages.success(request, "Profile updated successfully!")
        return redirect('profile')  # Redirect to profile page after saving

    return render(request, 'pro.html', {
        'user': user_instance,
        'catdata': categorydata,
        'loggedin': loggedin,
        'wishlist_count': wishlist_count,
        'cart_count': cart_count, 
       
        
    })

def change_password(request):
    # Check if the user is logged in by verifying 'email' in the session
    if 'email' not in request.session:
        messages.info(request, "Please log in to change your password.")
        return redirect('user_login')
    
    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
    else:
        loggedin = False
        wishlist_count = 0
        cart_count = 0

    user_email = request.session['email']
    categorydata = category.objects.all()
    # Check if the username from the URL matches the logged-in user
    user_instance = user.objects.get(useremail=user_email)
    
    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')

        # Verify current password
        if check_password(user_instance.password,current_password) :
            return render(request, 'change_password.html', {'error': 'Current password is incorrect'})
        
        # Check if the new password and confirmation match
        if new_password != confirm_password:
            return render(request, 'change_password.html', {'error': 'Passwords do not match'})

        # Update password
        user_instance.password = make_password(new_password)
        user_instance.save()
        
        messages.success(request, "Your password has been updated successfully!")
        return redirect('profile')  # Redirect to profile after successful password update

    return render(request, 'change_password.html', {
        'user': user_instance,
        'catdata': categorydata,
        'loggedin': loggedin,
        'wishlist_count': wishlist_count,
        'cart_count': cart_count,
        })


import random
import string
from django.core.mail import send_mail
from django.contrib import messages

def generate_password(email, phone):
    special_chars = "@#$%&*"
    random_special = random.choice(special_chars)
    random_digits = ''.join(random.choices(string.digits, k=3))
    email_part = email[:3]
    phone_part = phone[-3:] if phone else "000"
    new_password = f"{email_part}{random_special}{phone_part}{random_digits}"
    return new_password

def forget_password(request):
    if request.method == "POST":
        email = request.POST.get("email")
        
        try:
            user_instance = user.objects.get(useremail=email)
            phone = user_instance.userphone if user_instance.userphone else ""
            
            new_password = generate_password(email, phone)
            user_instance.password = make_password(new_password)  # You may need to hash this before saving
            user_instance.save()
            
            send_mail(
                "Password Reset - Shree Laxmi Watch Co.",
                f"Your new password is: {new_password}. Please change it after login.",
                "no-reply@shreelaxmiwatchco.com",
                [email],
                fail_silently=False,
            )
            messages.success(request, "A new password has been sent to your email.")
            return redirect("user_login")
        except user.DoesNotExist:
            messages.error(request, "Email not found. Please register first.")
            return redirect("signup")
    
    return render(request, "forget_password.html")

def edit_profile(request):
    if 'email' not in request.session:
        messages.info(request, "Please log in to view your profile.")
        return redirect('user_login')
    
    if 'email' in request.session:
        loggedin = True
        user_email = request.session['email']
        users = user.objects.get(useremail=user_email)
        wishlist_count = wishlist.objects.filter(username=users).count()
        cart_count = cart.objects.filter(username=users).count()
    else:
        loggedin = False
        wishlist_count = 0
        cart_count = 0

    categorydata = category.objects.all()
    
    user_email = request.session['email']
    user_instance = user.objects.get(useremail=user_email)  # Find user by email

    if request.method == 'POST':
        profile_picture = request.FILES.get('profile_picture')
        
        if profile_picture:
            user_instance.profile_picture = profile_picture  #
        user_instance.firstname = request.POST.get('firstname', user_instance.firstname)
        user_instance.lastname = request.POST.get('lastname', user_instance.lastname)
        user_instance.useremail = request.POST.get('useremail', user_instance.useremail)
        user_instance.userphone = request.POST.get('userphone', user_instance.userphone)
        user_instance.address = request.POST.get('address', user_instance.address)
        user_instance.save()
        
        messages.success(request, "Profile updated successfully!")
        return redirect('profile')
    
    return render(request,'edit_profile.html',{
        'user': user_instance,
        'catdata': categorydata,
        'loggedin': loggedin,
        'wishlist_count': wishlist_count,
        'cart_count': cart_count,} 
       )
from xhtml2pdf import pisa
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.shortcuts import render
from django.http import HttpResponse
from django.template.loader import render_to_string
from xhtml2pdf import pisa
from .models import order, order_det, user, payment
from django.http import HttpResponse
from xhtml2pdf import pisa
from reportlab.lib.pagesizes import letter
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics

# Register a font to use in the PDF


def generate_pdf(request, orderid):
    logger.debug("Request received!")  
    try:
       
        # Fetch order details
        orders = order.objects.get(order_id=orderid)
        order_details = order_det.objects.filter(order_id=orders)
        
        # Fetch user details associated with the order
        user_details = user.objects.get(username=orders.username.username)  # Assuming username is the FK
        
        # Fetch payment details associated with the order
        payment_details = payment.objects.get(payment_id=orders.payment_id.payment_id)
        # Prepare context for the template
        context = {
            'order': orders,
            'order_details': order_details,
            'user': user_details,
            'payment': payment_details,
        }
       
        # Render the HTML template with the context
        html = render_to_string('invoice_template.html', context)

        # Create a response object to serve the PDF as a download
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="invoice.pdf"'
        
        # Create PDF from HTML using xhtml2pdf
        pisa_status = pisa.CreatePDF(html, dest=response)
        
        # Check if the PDF was created successfully
        if pisa_status.err:
            print("PDF generation failed with error:", pisa_status.err)  # Debugging PDF creation failure
            return HttpResponse('Error generating PDF', status=500)
        
        return response
    
        
    except orders.DoesNotExist:
       
        print("Order not found")  # Debugging error handling
        return HttpResponse('Order not found', status=404)
    
    except user_details.DoesNotExist:
       
        print("User not found")  # Debugging error handling
        return HttpResponse('User not found', status=404)
    
    except payment_details.DoesNotExist:
        
        print("Payment not found")  # Debugging error handling
        return HttpResponse('Payment not found', status=404)
    


from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from .models import order, order_det  # Using the correct model names

def delete_order(request, order_id):
    # Fetch the order using the order_id (or 404 if it doesn't exist)
    order_instance = get_object_or_404(order, order_id=order_id)

    # Check if the user is allowed to delete the order (e.g., ensure the user is an admin)
   
    order_details = order_det.objects.filter(order_id=order_instance)
    order_details.delete() 

    # Delete the order itself
    order_instance.delete()

      
    messages.success(request, f"Order {order_instance.order_id} and its details have been deleted successfully.")
   
    
   
    return redirect('orders')  
from django.shortcuts import render
from django.contrib import messages
from django.db.models import Sum, Count
from .models import product, order, order_det, user

def generate_reports(request):
    report = None
    
    if request.method == 'POST':
        # Get the form data
        start_date = request.POST.get('start_date')
        end_date = request.POST.get('end_date')
        report_type = request.POST.get('report_type')
        category = request.POST.get('category')
        
        # Prepare the common query parameters
        filters = {'order_date_time__range': [start_date, end_date]}
        
        if category:
            filters['sub_cat_id__cat_name'] = category
        
        # Handle different report types
        if report_type == 'sales':
            # Sales Report: Total sales, product sold, etc.
            orders = order.objects.filter(**filters)
            order_details = order_det.objects.filter(order_id__in=orders)
            
            total_sales = order_details.aggregate(Sum('price'))['price__sum'] or 0
            total_orders = orders.count()
            
            # Prepare data to display
            report = {
                'title': 'Sales Report',
                'start_date': start_date,
                'end_date': end_date,
                'header1': 'Order ID',
                'header2': 'Product Name',
                'header3': 'Quantity Sold',
                'header4': 'Price',
                'header5': 'Total Sales',
                'data': order_details.values('order_id__order_id','product_id__product_name').annotate(
                    total_quantity=Count('qty'), 
                    total_price=Sum('price')
                )
            }

        elif report_type == 'orders':
            # Order Report: Total orders, status, user details, etc.
            orders = order.objects.filter(**filters)
            
            # Prepare data to display
            report = {
                'title': 'Order Report',
                'start_date': start_date,
                'end_date': end_date,
                'header1': 'Order ID',
                'header2': 'User',
                'header3': 'Amount',
                'header4': 'Status',
                'header5': 'Payment Mode',
                'data': orders.values('order_id', 'username__firstname', 'order_amount', 'delivery_status', 'payment_id__payment_mode')
            }

        elif report_type == 'inventory':
            # Inventory Report: Product quantity on hand and other info
            products = product.objects.all()
            
            # Prepare data to display
            report = {
                'title': 'Inventory Report',
                'start_date': start_date,
                'end_date': end_date,
                'header1': 'Product Name',
                'header2': 'Brand',
                'header3': 'Quantity in Stock',
                'header4': 'Category',
                'header5': 'Price',
                'data': products.values('product_name', 'brand_id__brand_name', 'product_quantity_on_hand', 'sub_cat_id__cat_name', 'product_price')
            }

        elif report_type == 'users':
            # User Activity Report: Number of orders placed by each user
            users = user.objects.all()
            
            report = {
                'title': 'User Activity Report',
                'start_date': start_date,
                'end_date': end_date,
                'header1': 'Username',
                'header2': 'First Name',
                'header3': 'Last Name',
                'header4': 'Email',
                'header5': 'Total Orders',
                'data': users.values('username', 'firstname', 'lastname', 'useremail').annotate(
                    total_orders=Count('order__id')
                )
            }
        
        messages.success(request, "Report Generated Successfully")
    
    return render(request, 'report.html', {'report': report})




def user_list(request):
    users = user.objects.all() 
    return render(request, 'user_list.html', {'users': users})

def delete_user(request, username):
    user_to_delete = get_object_or_404(user, username=username)
    user_to_delete.delete()
    return redirect('user_list')

# views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .forms import AdminProfileForm

@login_required(login_url='admin_login')
def admin_profile(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()  # Save the updated user profile
            return redirect('admin_profile')  # Redirect to the same page or a success page
    else:
        form = UserProfileForm(instance=request.user)
    
    return render(request, 'admin_profile.html', {'form': form})

from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from .models import order, order_det
from django.utils import timezone

def cancel_product(request):
    if request.method == 'POST':
        order_id = request.POST.get('order_id')
        cancel_reason = request.POST.get('cancel_reason')

        try:
            # Get the order by ID
            order_instance = get_object_or_404(order, id=order_id)

            # Find the products in this order
            # order_details = order_det.objects.filter(order_id=order_instance)

            # # Mark products as canceled and add the cancellation reason
            # for order_detail in order_details:
            #     order_detail.is_cancelled = True
            #     order_detail.cancel_reason = cancel_reason
            #     order_detail.save()

            # Optionally, update the overall order cancellation status
            order_instance.is_cancel = True
            order_instance.cancel_order_datetime = timezone.now()
            order_instance.cancel_order_description = cancel_reason
            order_instance.save()

            return JsonResponse({'success': True})

        except order.DoesNotExist:
            return JsonResponse({'success': False, 'message': 'Order not found'})

    return JsonResponse({'success': False, 'message': 'Invalid request'})


from django.shortcuts import render


def cancelled_orders(request):
    # Filter orders where is_cancel is True
    cancelled_orders = order.objects.filter(is_cancel=True)
    return render(request, 'cancelled_order_list.html', {'orders': cancelled_orders})

class HomeView(TemplateView):
    template_name = 'task.html'

