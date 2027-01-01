from django.urls import path
from . import views as v
from . import extras as x
from . import wallet as w
urlpatterns = [path("otp/send", v.send_otp), path("otp/verify", v.verify_otp), path("me", v.me),
    path("app/config", v.app_config),
    path("me/push", v.push_token),
    path("me/rules", v.accept_rules),
    path("me/profile", v.profile),
    path("me/voice", v.voice), path("me/delete", v.delete_account),
    path("wallet/order", w.create_order),
    path("wallet/verify", v.verify_payment), path("razorpay/webhook", v.razorpay_webhook), path("wallet/withdraw", v.withdraw), path("hosts", v.hosts),
    path("hosts/online", v.set_online), path("sessions", v.sessions),
    path("sessions/<int:pk>/audio", v.audio_token),
    path("sessions/<int:pk>/accept", v.accept_session),
    path("sessions/<int:pk>/connected", v.connected),
    path("sessions/<int:pk>/end", v.end_session), path("sessions/<int:pk>/messages", v.messages),
    path("me/extra", x.extra), path("me/gender", x.gender), path("favourites", x.favourite),
    path("public/hosts", x.public_hosts), path("me/recents", x.recents),
    path("sessions/<int:pk>/chat", x.first_message),
    path("sessions/<int:pk>/rate", v.rate), path("sessions/<int:pk>/report", v.report)]
