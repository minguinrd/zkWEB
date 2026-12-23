/** Spanish for every text in the app, by its English original. Messages from the server are
 * translated there, in backend/app/i18n.py. */
const ES = {
  // Shared
  Cancel: 'Cancelar',
  Close: 'Cerrar',
  Save: 'Guardar',
  Edit: 'Editar',
  'Edit {name}': 'Editar {name}',
  Delete: 'Eliminar',
  'Delete {name}': 'Eliminar {name}',
  'Delete {name}?': '¿Eliminar {name}?',
  Actions: 'Acciones',
  Retry: 'Reintentar',
  Never: 'Nunca',
  'Could not load this page': 'No se pudo cargar esta página',
  'The server answered with error {status}.': 'El servidor respondió con el error {status}.',
  'Cannot reach the zkWEB server.': 'No se puede conectar con el servidor de zkWEB.',
  'Type {text} to confirm': 'Escriba {text} para confirmar',
  'Page {page} of {pages}': 'Página {page} de {pages}',
  Previous: 'Anterior',
  Next: 'Siguiente',

  // Menu and login
  Main: 'Principal',
  Menu: 'Menú',
  Dashboard: 'Inicio',
  Users: 'Usuarios',
  Attendance: 'Asistencia',
  Reports: 'Reportes',
  Device: 'Dispositivo',
  Accounts: 'Cuentas',
  Activity: 'Actividad',
  'Log in': 'Iniciar sesión',
  'Log out': 'Cerrar sesión',
  'Install app': 'Instalar aplicación',
  Username: 'Nombre de usuario',
  Password: 'Contraseña',

  // Dashboard
  'Sync now': 'Sincronizar ahora',
  'Syncing…': 'Sincronizando…',
  '1 new punch': '1 ponche nuevo',
  '{count} new punches': '{count} ponches nuevos',
  Online: 'En línea',
  Busy: 'Ocupado',
  Offline: 'Sin conexión',
  'The K20 is not available': 'El K20 no está disponible',
  'The last sync failed': 'La última sincronización falló',
  'The K20 is {used}% full': 'El K20 está lleno al {used}%',
  'Once it is full it may stop recording punches. Check that there is a recent backup, then clear the punches on the Device page.':
    'Cuando se llene, puede dejar de registrar ponches. Compruebe que hay una copia de seguridad reciente y luego borre los ponches en la página Dispositivo.',
  'Backups are not running': 'No se están haciendo copias de seguridad',
  'Check that the backup folder exists and that the app can write to it.':
    'Compruebe que la carpeta de copias existe y que la aplicación puede escribir en ella.',
  History: 'Historial',
  'Stored punches': 'Ponches guardados',
  'Last sync': 'Última sincronización',
  'Last backup': 'Última copia de seguridad',
  Name: 'Nombre',
  'Serial number': 'Número de serie',
  Firmware: 'Firmware',
  Clock: 'Reloj',
  Unknown: 'Desconocido',
  'Punches on device': 'Ponches en el dispositivo',
  '{count} of {capacity} ({used}%)': '{count} de {capacity} ({used}%)',
  Fingerprints: 'Huellas',
  Backups: 'Copias de seguridad',
  "One a day, and the last 5 are kept on this server. Download one now and then to keep a copy elsewhere. They contain names, attendance and the app's accounts.":
    'Se hace una al día y las últimas 5 se guardan en este servidor. Descargue una de vez en cuando para tener una copia en otro lugar. Contienen nombres, asistencia y las cuentas de la aplicación.',
  'No backups yet.': 'Todavía no hay copias de seguridad.',
  Download: 'Descargar',
  'Download backup from {date}': 'Descargar la copia del {date}',

  // K20 users
  'Add user': 'Agregar usuario',
  'Edit user': 'Editar usuario',
  'Search users': 'Buscar usuarios',
  'Search by name or ID': 'Buscar por nombre o ID',
  ID: 'ID',
  Card: 'Tarjeta',
  Role: 'Rol',
  PIN: 'PIN',
  'No users match.': 'Ningún usuario coincide.',
  'No users on the K20 yet.': 'Todavía no hay usuarios en el K20.',
  Special: 'Especial',
  User: 'Usuario',
  Set: 'Definido',
  'Not set': 'No definido',
  'No. {list}': 'N.º {list}',
  None: 'Ninguna',
  'This removes the person and their fingerprints from the K20. Their punch history is kept here.':
    'Esto quita del K20 a la persona y sus huellas. Su historial de ponches se conserva aquí.',
  '{name} deleted from the K20': '{name} se eliminó del K20',
  '{name} saved on the K20': '{name} se guardó en el K20',
  'A number of up to 9 digits that does not start with 0':
    'Un número de hasta 9 dígitos que no empiece por 0',
  'Card number': 'Número de tarjeta',
  'Digits only': 'Solo dígitos',
  'Up to 8 digits': 'Hasta 8 dígitos',
  'Leave blank to keep the current PIN': 'Déjelo en blanco para conservar el PIN actual',
  'Remove PIN': 'Quitar PIN',
  'Device administrator': 'Administrador del dispositivo',
  'This person has a special role on the K20. Saving replaces it with user or administrator.':
    'Esta persona tiene un rol especial en el K20. Al guardar se reemplaza por usuario o administrador.',

  // Attendance and reports
  Person: 'Persona',
  Everyone: 'Todos',
  From: 'Desde',
  To: 'Hasta',
  'Clear filters': 'Quitar filtros',
  'Print or PDF': 'Imprimir o PDF',
  'Export CSV': 'Exportar CSV',
  'Export Excel': 'Exportar Excel',
  'No punches match.': 'Ningún ponche coincide.',
  Time: 'Fecha y hora',
  'State on device': 'Estado en el dispositivo',
  'Daily report': 'Reporte diario',
  Date: 'Fecha',
  First: 'Primero',
  Last: 'Último',
  'Hours between': 'Horas entre ambos',
  'All punches': 'Todos los ponches',

  // Device
  "Copies the server's date and time to the K20.":
    'Copia la fecha y la hora del servidor al K20.',
  'Set clock to server time': 'Poner la hora del servidor',
  'Clock updated on the K20': 'Reloj del K20 actualizado',
  Restart: 'Reiniciar',
  'The K20 is unavailable for about a minute.':
    'El K20 no está disponible durante un minuto aproximadamente.',
  'Restart the K20?': '¿Reiniciar el K20?',
  'Nobody can punch in or out until it finishes restarting.':
    'Nadie puede ponchar hasta que termine de reiniciarse.',
  'The K20 is restarting': 'El K20 se está reiniciando',
  'Punches on the device': 'Ponches en el dispositivo',
  'Frees memory on the K20. Every punch is saved here first; if that fails, nothing is cleared.':
    'Libera memoria en el K20. Primero se guardan aquí todos los ponches; si eso falla, no se borra nada.',
  'Clear punches': 'Borrar ponches',
  'Clear all punches from the K20?': '¿Borrar todos los ponches del K20?',
  'They are saved here first, but the K20 cannot get them back.':
    'Primero se guardan aquí, pero el K20 no puede recuperarlos.',
  CLEAR: 'BORRAR',
  '{count} punches cleared from the K20': '{count} ponches borrados del K20',

  // Accounts
  Viewer: 'Consulta',
  Operator: 'Operador',
  Administrator: 'Administrador',
  'Add account': 'Agregar cuenta',
  'Edit account': 'Editar cuenta',
  'People who can log in to this app. Viewers see and export attendance. Operators can also sync and manage ordinary K20 users. Administrators can do everything. The people who punch on the K20 are on the Users page.':
    'Personas que pueden iniciar sesión en esta aplicación. Consulta ve y exporta la asistencia. Operador también puede sincronizar y gestionar los usuarios normales del K20. Administrador puede hacer todo. Las personas que ponchan en el K20 están en la página Usuarios.',
  'They are logged out at once and can no longer log in.':
    'Su sesión se cierra de inmediato y ya no podrá iniciar sesión.',
  'Account {name} deleted': 'Cuenta {name} eliminada',
  'Account {name} saved': 'Cuenta {name} guardada',
  'Up to 32 letters, numbers, dots, hyphens or underscores':
    'Hasta 32 letras sin tilde, números, puntos, guiones o guiones bajos',
  'Leave blank to keep the current password.':
    'Déjela en blanco para conservar la contraseña actual.',
  'At least {min} characters.': 'Al menos {min} caracteres.',
  'Password changed': 'Contraseña cambiada',
  'Current password': 'Contraseña actual',
  'New password': 'Contraseña nueva',
  'At least {min} characters. Your other devices will be logged out.':
    'Al menos {min} caracteres. Se cerrará la sesión en sus otros dispositivos.',
  'Change password': 'Cambiar contraseña',
  'Change password for {name}': 'Cambiar la contraseña de {name}',

  // Activity
  "Changes made through this app: K20 users, accounts, device actions and backup downloads. Changes made on the K20's own keypad are not recorded.":
    'Cambios hechos desde esta aplicación: usuarios del K20, cuentas, acciones del dispositivo y descargas de copias de seguridad. Los cambios hechos en el teclado del K20 no se registran.',
  Account: 'Cuenta',
  Action: 'Acción',
  Details: 'Detalles',
  'Nothing recorded yet.': 'Todavía no hay nada registrado.',
}

type Lang = 'en' | 'es'

/** A cookie, so that the server and its download links know the language too. */
function remember(lang: Lang) {
  document.cookie = `lang=${lang}; path=/; max-age=31536000; samesite=strict`
}

const saved = /(?:^|; )lang=(en|es)/.exec(document.cookie)?.[1] as Lang | undefined
/** Fixed while the page is open; changing it loads the page again. */
export const lang: Lang = saved ?? (navigator.language.startsWith('es') ? 'es' : 'en')
remember(lang)
document.documentElement.lang = lang

export function changeLang(next: Lang) {
  remember(next)
  window.location.reload()
}

/** The text in the current language, with {placeholders} filled in. */
export function t(text: keyof typeof ES, values: Record<string, string | number> = {}): string {
  const template: string = lang === 'es' ? ES[text] : text
  return template.replace(/\{(\w+)\}/g, (_, key) => String(values[key]))
}
