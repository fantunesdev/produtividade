from django import forms


class BaseForm(forms.ModelForm):
    """Shared ModelForm defaults used by the server-rendered MyProd apps."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        excluded_widgets = (
            forms.CheckboxInput,
            forms.CheckboxSelectMultiple,
            forms.FileInput,
            forms.HiddenInput,
            forms.RadioSelect,
        )
        for field in self.fields.values():
            if isinstance(field.widget, excluded_widgets):
                continue
            classes = field.widget.attrs.get('class', '').split()
            if 'form-control' not in classes:
                field.widget.attrs['class'] = ' '.join([*classes, 'form-control']).strip()
