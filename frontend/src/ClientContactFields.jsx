import { Field } from './components'

export default function ClientContactFields({ values, set }) {
  return (
    <section className="client-contact-fields" aria-label="Contacto adicional opcional">
      <h3>Contacto adicional (opcional)</h3>
      <small>Si completas otro dato, indica también el nombre del contacto.</small>
      <Field
        label="Nombre del contacto"
        value={values.contact_name}
        onChange={(event) => set('contact_name', event.target.value)}
      />
      <Field
        label="Cargo (opcional)"
        value={values.contact_position}
        onChange={(event) => set('contact_position', event.target.value)}
      />
      <Field
        label="Teléfono del contacto (opcional)"
        value={values.contact_phone}
        onChange={(event) => set('contact_phone', event.target.value)}
      />
      <Field
        label="Correo del contacto (opcional)"
        type="email"
        value={values.contact_email}
        onChange={(event) => set('contact_email', event.target.value)}
      />
    </section>
  )
}
