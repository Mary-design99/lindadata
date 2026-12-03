from django.db import models

# Create your models here.
import uuid
from datetime import timedelta
from django.utils import timezone


class VisitorLog(models.Model):
    CHANNEL_CHOICES = [
        ("QR", "QR Smartphone"),
        ("KABAMBE", "Guard Masked + SMS"),
        ("USSD", "USSD (*384*5520#)"),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    full_name = models.CharField(max_length=150)
    national_id = models.CharField(max_length=30)
    phone_number = models.CharField(max_length=20)
    channel = models.CharField(max_length=15, choices=CHANNEL_CHOICES, default="QR")
    purpose = models.CharField(max_length=150)
    consent_given = models.BooleanField(default=True)
    legal_hold = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    purge_at = models.DateTimeField(blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.purge_at:
            self.purge_at = timezone.now() + timedelta(days=30)
        super().save(*args, **kwargs)


class DeletionCertificate(models.Model):
    cert_code = models.CharField(max_length=30, unique=True)
    phone_number = models.CharField(max_length=20)
    records_purged = models.IntegerField(default=0)
    issued_at = models.DateTimeField(auto_now_add=True)


class MpesaSubscription(models.Model):
    organization_name = models.CharField(max_length=150, default="Demo Kenyan Organization")
    phone_number = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=1000.00)
    checkout_request_id = models.CharField(max_length=100, unique=True)
    mpesa_receipt = models.CharField(max_length=50, blank=True, null=True)
    status = models.CharField(max_length=15, default="PENDING")  # PENDING | SUCCESS | FAILED
    created_at = models.DateTimeField(auto_now_add=True)


class AuditLog(models.Model):
    actor = models.CharField(max_length=150)
    reference_number = models.CharField(max_length=100, blank=True)
    action = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

