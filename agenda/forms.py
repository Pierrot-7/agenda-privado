
from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Q
from .models import Evento, Turma

class TurmaForm(forms.ModelForm):
    class Meta:
        model = Turma
        fields = ['nome', 'disciplina', 'periodo', 'descricao']
        widgets = {
            'nome': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: INFO 4V'
            }),
            'disciplina': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Projeto de Desenvolvimento de Software'
            }),
            'periodo': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: 2026.1'
            }),
            'descricao': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Observações sobre a turma (opcional)...'
            }),
        }
        

class EventoForm(forms.ModelForm):
    class Meta:
        model = Evento
        fields = [
            "titulo",
            "tipo",
            "data",
            "horario_inicio",
            "horario_fim",
            "turma",
            "local",
            "descricao",
        ]

        labels = {
            "titulo": "Título do evento",
            "tipo": "Tipo de evento",
            "data": "Data",
            "horario_inicio": "Horário de início",
            "horario_fim": "Horário de término",
            "turma": "Turma relacionada",
            "local": "Local",
            "descricao": "Descrição ou observações",
        }

        widgets = {
            "titulo": forms.TextInput(attrs={
                "placeholder": "Ex.: Reunião pedagógica",
            }),
            # type="date" só aceita AAAA-MM-DD. Sem o format, o locale pt-br
            # preenche dd/mm/aaaa e o campo aparece vazio na tela de edição.
            "data": forms.DateInput(format="%Y-%m-%d", attrs={
                "type": "date",
            }),
            "horario_inicio": forms.TimeInput(format="%H:%M", attrs={
                "type": "time",
            }),
            "horario_fim": forms.TimeInput(format="%H:%M", attrs={
                "type": "time",
            }),
            "local": forms.TextInput(attrs={
                "placeholder": "Ex.: Sala 05",
            }),
            "descricao": forms.Textarea(attrs={
                "rows": 4,
                "placeholder": "Informações adicionais...",
            }),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["turma"].empty_label = "Nenhuma turma (Opcional para compromissos)"

    def clean(self):
        cleaned_data = super().clean()

        titulo = cleaned_data.get("titulo")
        tipo = cleaned_data.get("tipo")
        data = cleaned_data.get("data")
        inicio = cleaned_data.get("horario_inicio")
        fim = cleaned_data.get("horario_fim")
        turma = cleaned_data.get("turma")
        local = (cleaned_data.get("local") or "").strip()

        if tipo in ["prova", "trabalho", "reposicao"] and not turma:
            self.add_error(
                "turma",
                "Selecione uma turma para cadastrar uma avaliação."
            )

        if inicio and fim and fim <= inicio:
            self.add_error(
                "horario_fim",
                "O horário de término deve ser posterior ao início."
            )
        if titulo and tipo and data and inicio:
            filtro_duplicado = Evento.objects.filter(
                titulo__iexact=titulo.strip(),
                tipo=tipo,
                data=data,
                horario_inicio=inicio,
                turma=turma,
            )
            if local:
                filtro_duplicado = filtro_duplicado.filter(local__iexact=local)
            else:
                filtro_duplicado = filtro_duplicado.filter(Q(local__isnull=True) | Q(local=""))

            if self.instance.pk:
                filtro_duplicado = filtro_duplicado.exclude(pk=self.instance.pk)

            if filtro_duplicado.exists():
                raise ValidationError(
                    "Já existe um compromisso ou avaliação cadastrado com essas mesmas informações."
                )

        return cleaned_data
