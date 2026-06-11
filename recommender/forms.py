from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User


class RegisterForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'username', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')


class ResumeScanForm(forms.Form):
    cv_text = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 10,
            'placeholder': 'Paste your CV or resume text here...',
        }),
        required=False,
        label='CV Text',
    )
    resume_file = forms.FileField(
        required=False,
        label='Upload Resume',
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.txt,.pdf,.doc,.docx'}),
    )
    profile_title = forms.CharField(
        max_length=255,
        required=False,
        label='Profile Name',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g. Software Engineer Profile',
        }),
    )

    def clean(self):
        cleaned = super().clean()
        cv_text = cleaned.get('cv_text', '').strip()
        resume_file = cleaned.get('resume_file')

        if not cv_text and not resume_file:
            raise forms.ValidationError('Provide CV text or upload a resume file.')

        return cleaned


class RenameResumeForm(forms.Form):
    profile_title = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['profile_title'].label = 'New Profile Name'
