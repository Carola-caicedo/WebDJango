from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils import timezone

from .password_policy import is_valid_password
from .forms import PasswordResetRequestForm, SetPasswordForm
from .models import LoginAttempt

User = get_user_model()


# ==========================================================
# HU-03: RECUPERACIÓN DE CONTRASEÑA
# ==========================================================
class TestRecuperarPassword(TestCase):

    def test_reglas_contrasena_valida(self):
        """CA-03.5: La contraseña debe tener al menos 8 caracteres, mayúscula, minúscula y número."""
        self.assertTrue(is_valid_password("ClaveSegura123"))
        self.assertFalse(is_valid_password("corta1"))           # Menos de 8 caracteres
        self.assertFalse(is_valid_password("sinmayuscula123"))  # Falta mayúscula
        self.assertFalse(is_valid_password("SINMINUSCULA123"))  # Falta minúscula
        self.assertFalse(is_valid_password("SoloLetrasSinNum")) # Falta número

    def test_formulario_recuperacion_valida_correo(self):
        """CA-03.1: El formulario de recuperación acepta correos válidos y rechaza inválidos."""
        # Correo con formato válido
        form_valido = PasswordResetRequestForm(data={'email': 'estudiante@correo.com'})
        self.assertTrue(form_valido.is_valid())

        # Correo con formato no válido
        form_invalido = PasswordResetRequestForm(data={'email': 'no-es-un-correo'})
        self.assertFalse(form_invalido.is_valid())

    def test_formulario_rechaza_claves_que_no_coinciden(self):
        """El formulario de cambio de clave debe rechazar si password y password2 no son iguales."""
        form = SetPasswordForm(data={
            'password': 'NuevaClave123',
            'password2': 'OtraClaveDistinta123',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('password2', form.errors)

    def test_cambio_clave_actualiza_usuario(self):
        """CA-03.7: La contraseña anterior deja de servir y la nueva sí permite el acceso."""
        usuario = User.objects.create_user(
            username='carlos@correo.com',
            email='carlos@correo.com',
            password='PasswordVieja123',
        )

        # Simulamos que se actualiza la contraseña
        usuario.set_password('PasswordNueva123')
        usuario.save()

        # Verificamos que la vieja ya no sirve y la nueva sí
        self.assertFalse(usuario.check_password('PasswordVieja123'))
        self.assertTrue(usuario.check_password('PasswordNueva123'))


# ==========================================================
# HU-04: CERRAR SESIÓN
# ==========================================================
class TestCerrarSesion(TestCase):

    def setUp(self):
        self.usuario = User.objects.create_user(
            username='estudiante@correo.com',
            email='estudiante@correo.com',
            password='Password123',
        )

    def test_logout_redirige_a_login(self):
        """CA-04.3: Al cerrar sesión se debe redirigir a la vista de login."""
        self.client.login(username='estudiante@correo.com', password='Password123')
        respuesta = self.client.post(reverse('logout'))
        self.assertRedirects(respuesta, reverse('login'))

    def test_logout_elimina_sesion_del_servidor(self):
        """CA-04.2: Al cerrar sesión se invalida la sesión en el servidor."""
        self.client.login(username='estudiante@correo.com', password='Password123')
        self.client.post(reverse('logout'))
        # El ID de usuario autenticado ya no debe existir en la sesión
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_no_puede_entrar_a_home_sin_iniciar_sesion(self):
        """CA-04.4: Un usuario sin sesión activa no puede acceder a páginas privadas."""
        respuesta = self.client.get(reverse('home'))
        # Debe redirigir al login (código 302)
        self.assertEqual(respuesta.status_code, 302)


# ==========================================================
# HU-05: LÍMITE DE INTENTOS FALLIDOS (BLOQUEO)
# ==========================================================
class TestBloqueoIntentosFallidos(TestCase):

    def setUp(self):
        self.usuario = User.objects.create_user(
            username='bloqueo@correo.com',
            email='bloqueo@correo.com',
            password='Password123',
        )

    def test_bloqueo_al_quinto_intento_fallido(self):
        """CA-05.1, CA-05.2, CA-05.3: Al quinto fallo consecutivo, la cuenta se bloquea con mensaje comprensible."""
        # 4 intentos con clave incorrecta
        for _ in range(4):
            self.client.post(reverse('login'), {'email': 'bloqueo@correo.com', 'password': 'WrongPassword'})

        # Intento número 5: debe disparar el bloqueo
        respuesta = self.client.post(reverse('login'), {'email': 'bloqueo@correo.com', 'password': 'WrongPassword'})
        mensajes = [str(m) for m in get_messages(respuesta.wsgi_request)]
        self.assertTrue(any('bloqueada' in m.lower() for m in mensajes))

        # Verificar en la base de datos que está registrado el bloqueo
        intento = LoginAttempt.objects.get(email='bloqueo@correo.com')
        self.assertEqual(intento.failed_attempts, 5)
        self.assertIsNotNone(intento.blocked_until)

    def test_login_exitoso_reinicia_intentos(self):
        """CA-05.5: Un inicio de sesión correcto reinicia el contador de intentos fallidos."""
        # 3 intentos fallidos previos
        for _ in range(3):
            self.client.post(reverse('login'), {'email': 'bloqueo@correo.com', 'password': 'WrongPassword'})

        # Ahora ingresa con la contraseña correcta
        respuesta = self.client.post(reverse('login'), {'email': 'bloqueo@correo.com', 'password': 'Password123'})
        self.assertRedirects(respuesta, reverse('home'))

        # El registro de intentos fallidos debe haberse eliminado/reiniciado
        self.assertFalse(LoginAttempt.objects.filter(email='bloqueo@correo.com').exists())

    def test_desbloqueo_tras_periodo_de_espera(self):
        """CA-05.4: Una vez vencido el período de bloqueo (15 min), el usuario puede volver a intentar."""
        # Creamos un bloqueo simulado que ya expiró hace 1 minuto
        LoginAttempt.objects.create(
            email='bloqueo@correo.com',
            ip_address='127.0.0.1',
            failed_attempts=5,
            blocked_until=timezone.now() - timedelta(minutes=1),
        )

        # Ahora el usuario inicia sesión con sus datos correctos y debe poder entrar
        respuesta = self.client.post(reverse('login'), {'email': 'bloqueo@correo.com', 'password': 'Password123'})
        self.assertRedirects(respuesta, reverse('home'))
