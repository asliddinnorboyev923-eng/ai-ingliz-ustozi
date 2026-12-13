from django.contrib import admin

from apps.billing.models import Payment, Plan, Subscription

admin.site.register([Plan, Subscription, Payment])
