from django import forms

from .models import ContactMessage


class ContactForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.HiddenInput, label="")

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "subject", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name", "placeholder": "Ism va familiya"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email", "placeholder": "ixtiyoriy"}),
            "phone": forms.TextInput(attrs={"autocomplete": "tel", "placeholder": "ixtiyoriy"}),
            "subject": forms.TextInput(attrs={"placeholder": "Murojaat mavzusi"}),
            "message": forms.Textarea(attrs={"rows": 6, "placeholder": "Murojaat matni"}),
        }
        labels = {
            "name": "Ism va familiya",
            "email": "Elektron pochta",
            "phone": "Telefon",
            "subject": "Mavzu",
            "message": "Xabar",
        }

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get("email") and not cleaned.get("phone"):
            raise forms.ValidationError("Bog'lanish uchun email yoki telefonni ko'rsatishingizni so'raymiz.")
        return cleaned
