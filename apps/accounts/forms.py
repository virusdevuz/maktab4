"""Public authentication forms: login by email/nickname and registration."""
import logging

from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.template import loader
from django.utils import timezone

from allauth.socialaccount.forms import SignupForm as SocialSignupForm

from apps.core.templatetags.ui import translate_label

from .emails import LOGO_CID, BrandedEmailMultiAlternatives, email_logo_attachment
from .models import UserProfile

logger = logging.getLogger(__name__)


User = get_user_model()


class SchoolAuthenticationForm(AuthenticationForm):
    username = forms.CharField(
        label="Email yoki nikname",
        widget=forms.TextInput(
            attrs={
                "autofocus": True,
                "autocomplete": "username",
                "class": "field",
                "placeholder": "email yoki nikname",
            }
        ),
    )
    password = forms.CharField(
        label="Parol",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "autocomplete": "current-password",
                "class": "field",
                "placeholder": "parol",
            }
        ),
    )
    error_messages = {
        **AuthenticationForm.error_messages,
        "invalid_login": "Bunday akkaunt yo‘q yoki parol noto‘g‘ri.",
        "inactive": "Bu akkaunt faol emas.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs["placeholder"] = translate_label(
            "Email yoki nikname"
        )
        self.fields["password"].widget.attrs["placeholder"] = translate_label("parol")

    def clean(self):
        identifier = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        if identifier and password:
            self.user_cache = authenticate(
                self.request, username=identifier, password=password
            )
            if self.user_cache is None:
                exists = User.objects.filter(
                    Q(username__iexact=identifier) | Q(email__iexact=identifier)
                ).exists()
                if not exists:
                    raise ValidationError(
                        "Bunday akkaunt yo‘q. Iltimos, ro‘yxatdan o‘ting.",
                        code="no_account",
                    )
                raise ValidationError(
                    "Parol noto‘g‘ri. Qayta urinib ko‘ring.",
                    code="invalid_login",
                )
            self.confirm_login_allowed(self.user_cache)
        return self.cleaned_data


class RegistrationForm(UserCreationForm):
    first_name = forms.CharField(
        label="Ism",
        max_length=150,
        widget=forms.TextInput(
            attrs={"class": "field", "autocomplete": "given-name", "placeholder": "Ism"}
        ),
    )
    last_name = forms.CharField(
        label="Familiya",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "field",
                "autocomplete": "family-name",
                "placeholder": "Familiya",
            }
        ),
    )
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(
            attrs={"class": "field", "autocomplete": "email", "placeholder": "email"}
        ),
    )
    username = forms.CharField(
        label="Nikname",
        max_length=150,
        help_text="Saytda ko‘rinadigan ism. Faqat harflar, raqamlar va @ . + - _ belgilari.",
        widget=forms.TextInput(
            attrs={
                "class": "field",
                "autocomplete": "username",
                "placeholder": "nikname",
            }
        ),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "username")

    error_messages = {
        **UserCreationForm.error_messages,
        "password_mismatch": "Parollar mos kelmadi.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.order_fields(
            ["first_name", "last_name", "email", "username", "password1", "password2"]
        )
        self.fields["first_name"].widget.attrs["placeholder"] = translate_label("Ism")
        self.fields["last_name"].widget.attrs["placeholder"] = translate_label(
            "Familiya"
        )
        self.fields["email"].widget.attrs["placeholder"] = translate_label("email")
        self.fields["username"].widget.attrs["placeholder"] = translate_label("nikname")
        self.fields["password1"].widget.attrs.update(
            {
                "class": "field",
                "autocomplete": "new-password",
                "placeholder": translate_label("parol"),
                "data-password-input": "",
                "aria-describedby": "password-requirements",
            }
        )
        self.fields["password2"].widget.attrs.update(
            {
                "class": "field",
                "autocomplete": "new-password",
                "placeholder": translate_label("parolni tasdiqlang"),
            }
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("Bu email allaqachon ro‘yxatdan o‘tgan.")
        return email

    def clean_username(self):
        nickname = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=nickname).exists():
            raise ValidationError("Bu nikname band. Boshqa nikname tanlang.")
        return nickname


class SchoolPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(
        label="Email",
        max_length=254,
        widget=forms.EmailInput(
            attrs={
                "class": "field",
                "autocomplete": "email",
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs["placeholder"] = translate_label("Email")

    def send_mail(
        self,
        subject_template_name,
        email_template_name,
        context,
        from_email,
        to_email,
        html_email_template_name=None,
    ):
        """Send a text + branded HTML reset message with an inline logo."""
        subject = loader.render_to_string(subject_template_name, context)
        subject = "".join(subject.splitlines())
        body = loader.render_to_string(email_template_name, context)

        logo = email_logo_attachment()
        email_context = {
            **context,
            "email_logo_cid": LOGO_CID if logo is not None else "",
        }

        email_message = BrandedEmailMultiAlternatives(
            subject, body, from_email, [to_email]
        )
        if html_email_template_name is not None:
            html_email = loader.render_to_string(
                html_email_template_name, email_context
            )
            email_message.attach_alternative(html_email, "text/html")
        if logo is not None:
            email_message.attach(logo)

        try:
            email_message.send()
        except Exception:
            logger.exception(
                "Failed to send password reset email to user %s",
                context["user"].pk,
            )


class SchoolSetPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "field")


class SchoolSocialSignupForm(SocialSignupForm):
    """Extra guard for the rare case where allauth shows its signup form."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "email" in self.fields:
            self.fields["email"].disabled = True
        for field in self.fields.values():
            if not isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.setdefault("class", "field")

    def clean_email(self):
        email = super().clean_email().strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                translate_label(
                    "Bu email allaqachon ro‘yxatdan o‘tgan. Parol bilan kiring "
                    "va profilingizdan Google akkauntni ulang."
                )
            )
        return email


class ProfileForm(forms.ModelForm):
    """Edit the public account fields and the extended user profile."""

    first_name = forms.CharField(
        label="Ism",
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "given-name"}),
    )
    last_name = forms.CharField(
        label="Familiya",
        max_length=150,
        widget=forms.TextInput(attrs={"autocomplete": "family-name"}),
    )
    email = forms.EmailField(
        label="Email",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
    )
    birth_year = forms.IntegerField(
        label="Tug‘ilgan yili",
        required=False,
        min_value=1900,
        max_value=timezone.now().year,
        widget=forms.NumberInput(attrs={"placeholder": "Masalan, 1985"}),
    )
    remove_avatar = forms.BooleanField(
        label="Avatarni o‘chirish",
        required=False,
    )

    class Meta:
        model = UserProfile
        fields = ["gender", "bio", "avatar", "address", "profession"]
        widgets = {
            "bio": forms.Textarea(
                attrs={"rows": 5, "placeholder": "O‘zingiz, faoliyatingiz yoki qiziqishlaringiz haqida."}
            ),
            "address": forms.TextInput(attrs={"placeholder": "Shahar, tuman, ko‘cha"}),
            "profession": forms.TextInput(attrs={"placeholder": "Masalan, o‘qituvchi"}),
            "avatar": forms.FileInput(attrs={"accept": "image/*"}),
        }
        labels = {
            "gender": "Jinsi",
            "bio": "O‘zi haqida",
            "avatar": "Avatar",
            "address": "Yashash manzili",
            "profession": "Kasbi",
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["first_name"].initial = user.first_name
            self.fields["last_name"].initial = user.last_name
            self.fields["email"].initial = user.email
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                continue
            field.widget.attrs.setdefault("class", "field")
        self.fields["birth_year"].widget.attrs["placeholder"] = translate_label(
            "Masalan, 1985"
        )
        self.fields["bio"].widget.attrs["placeholder"] = translate_label(
            "O‘zingiz, faoliyatingiz yoki qiziqishlaringiz haqida."
        )
        self.fields["address"].widget.attrs["placeholder"] = translate_label(
            "Shahar, tuman, ko‘cha"
        )
        self.fields["profession"].widget.attrs["placeholder"] = translate_label(
            "Masalan, o‘qituvchi"
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        duplicate = User.objects.filter(email__iexact=email)
        if self.user is not None:
            duplicate = duplicate.exclude(pk=self.user.pk)
        if duplicate.exists():
            raise ValidationError("Bu email boshqa foydalanuvchida ro‘yxatdan o‘tgan.")
        return email

    def clean_birth_year(self):
        year = self.cleaned_data.get("birth_year")
        if year and year > timezone.now().year:
            raise ValidationError("Tug‘ilgan yil kelajakda bo‘lishi mumkin emas.")
        return year

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.birth_year = self.cleaned_data.get("birth_year")
        if self.user is not None:
            self.user.first_name = self.cleaned_data["first_name"].strip()
            self.user.last_name = self.cleaned_data["last_name"].strip()
            self.user.email = self.cleaned_data["email"]
        if self.cleaned_data.get("remove_avatar") and not self.files.get("avatar"):
            if profile.avatar:
                try:
                    profile.avatar.delete(save=False)
                except OSError:
                    # Windows can keep the previous response's file handle
                    # open briefly. The database field is still cleared.
                    pass
            profile.avatar = ""
        if commit:
            if self.user is not None:
                self.user.save(update_fields=["first_name", "last_name", "email"])
            profile.save()
        return profile
