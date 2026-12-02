export function additionalContact(values) {
  const contact = {
    name: values.contact_name.trim(),
    position: values.contact_position.trim(),
    phone: values.contact_phone.trim(),
    email: values.contact_email.trim(),
  }
  if (!Object.values(contact).some(Boolean)) return undefined
  if (!contact.name) throw new Error('Escribe el nombre del contacto adicional.')
  return contact
}
