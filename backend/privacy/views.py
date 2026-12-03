from django.shortcuts import render

# Create your views here.
import uuid
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .models import VisitorLog, DeletionCertificate, MpesaSubscription, AuditLog
from .serializers import VisitorLogSerializer, UnmaskedVisitorSerializer, AuditLogSerializer
from .daraja import trigger_stk_push


@api_view(["GET", "POST"])
def visitor_logs(request):
    if request.method == "GET":
        # Auto-purge expired non-held records on read
        expired = VisitorLog.objects.filter(purge_at__lte=timezone.now(), legal_hold=False)
        expired_count = expired.count()
        if expired_count > 0:
            expired.delete()
            AuditLog.objects.create(
                actor="System Retention Cron",
                action=f"Auto-purged {expired_count} expired visitor records (30-day rule).",
            )

        logs = VisitorLog.objects.order_by("-created_at")
        return Response(VisitorLogSerializer(logs, many=True).data)

    serializer = VisitorLogSerializer(data=request.data)
    if serializer.is_valid():
        obj = serializer.save()
        sms_notice = (
            f"SMS sent to {obj.phone_number}: Visit logged under Kenya DPA 2019 "
            f"(auto-deletes in 30 days). Reply DELETE to erase early."
        )
        return Response(
            {"visitor": VisitorLogSerializer(obj).data, "sms_receipt": sms_notice},
            status=status.HTTP_201_CREATED,
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
def erase_citizen_data(request):
    phone = request.data.get("phone_number", "").strip()
    if not phone:
        return Response({"error": "Phone number is required"}, status=400)

    deletable = VisitorLog.objects.filter(phone_number=phone, legal_hold=False)
    count = deletable.count()
    deletable.delete()

    cert_code = f"ODPC-DEL-{uuid.uuid4().hex[:6].upper()}"
    cert = DeletionCertificate.objects.create(
        cert_code=cert_code, phone_number=phone, records_purged=count
    )
    AuditLog.objects.create(
        actor=f"Citizen Erasure Request ({phone[:4]}***)",
        reference_number=cert_code,
        action=f"Purged {count} non-held records under Section 40 Right of Erasure.",
    )
    return Response({
        "cert_code": cert.cert_code,
        "records_purged": count,
        "issued_at": cert.issued_at,
    })


@api_view(["POST"])
def toggle_legal_hold(request, pk):
    try:
        log = VisitorLog.objects.get(pk=pk)
        log.legal_hold = not log.legal_hold
        log.save()
        AuditLog.objects.create(
            actor="DPO Admin",
            reference_number=str(log.id)[:8],
            action=f"Set Legal Hold = {log.legal_hold} on visitor record.",
        )
        return Response({"id": str(log.id), "legal_hold": log.legal_hold})
    except VisitorLog.DoesNotExist:
        return Response({"error": "Record not found"}, status=404)


@api_view(["POST"])
def investigation_unmask(request):
    ob_number = request.data.get("ob_number", "").strip()
    officer_name = request.data.get("officer_name", "").strip()
    if not ob_number or not officer_name:
        return Response({"error": "Police OB / Court Order and Officer Name required"}, status=400)

    AuditLog.objects.create(
        actor=f"DPO Authorized ({officer_name})",
        reference_number=ob_number,
        action=f"Lawful Section 51 unmasking executed under Ref: {ob_number}",
    )
    logs = VisitorLog.objects.order_by("-created_at")
    return Response({
        "logs": UnmaskedVisitorSerializer(logs, many=True).data,
        "audit_logs": AuditLogSerializer(AuditLog.objects.order_by("-created_at")[:10], many=True).data,
    })


@api_view(["GET"])
def list_audit_logs(request):
    logs = AuditLog.objects.order_by("-created_at")[:15]
    return Response(AuditLogSerializer(logs, many=True).data)


@api_view(["POST"])
def initiate_mpesa_subscription(request):
    phone = request.data.get("phone_number", "254712345678").strip()
    amount = int(request.data.get("amount", 1000))
    res = trigger_stk_push(phone, amount)

    checkout_id = res.get("CheckoutRequestID", f"ws_CO_{uuid.uuid4().hex[:8]}")
    is_demo = res.get("is_demo", False)

    sub = MpesaSubscription.objects.create(
        phone_number=phone,
        amount=amount,
        checkout_request_id=checkout_id,
        mpesa_receipt=f"SL{uuid.uuid4().hex[:7].upper()}" if is_demo else None,
        status="SUCCESS" if is_demo else "PENDING",
    )
    return Response({
        "checkout_request_id": sub.checkout_request_id,
        "status": sub.status,
        "mpesa_receipt": sub.mpesa_receipt,
        "message": res.get("CustomerMessage", "STK Push sent to phone"),
    })


@api_view(["POST"])
def mpesa_callback(request):
    body = request.data.get("Body", {}).get("stkCallback", {})
    checkout_id = body.get("CheckoutRequestID")
    result_code = body.get("ResultCode")

    if checkout_id:
        sub = MpesaSubscription.objects.filter(checkout_request_id=checkout_id).first()
        if sub:
            if result_code == 0:
                items = body.get("CallbackMetadata", {}).get("Item", [])
                receipt = next((i["Value"] for i in items if i["Name"] == "MpesaReceiptNumber"), "CONFIRMED")
                sub.status = "SUCCESS"
                sub.mpesa_receipt = receipt
            else:
                sub.status = "FAILED"
            sub.save()
    return Response({"ResultCode": 0, "ResultDesc": "Accepted"})


@api_view(["GET"])
def mpesa_status(request, checkout_id):
    sub = MpesaSubscription.objects.filter(checkout_request_id=checkout_id).first()
    if not sub:
        return Response({"error": "Transaction not found"}, status=404)
    return Response({
        "status": sub.status,
        "mpesa_receipt": sub.mpesa_receipt,
    })
