import test from 'node:test'
import assert from 'node:assert/strict'
import { additionalContact } from '../src/client-contact.js'

test('an empty optional contact is omitted', () => {
  assert.equal(
    additionalContact({
      contact_name: ' ',
      contact_position: '',
      contact_phone: '',
      contact_email: '',
    }),
    undefined,
  )
})

test('contact details require a name and are trimmed before submission', () => {
  assert.throws(
    () =>
      additionalContact({
        contact_name: '',
        contact_position: '',
        contact_phone: ' +504 9999-1111 ',
        contact_email: '',
      }),
    /nombre del contacto adicional/,
  )
  assert.deepEqual(
    additionalContact({
      contact_name: ' Ana López ',
      contact_position: ' Compras ',
      contact_phone: ' +504 9999-1111 ',
      contact_email: ' ana@example.test ',
    }),
    {
      name: 'Ana López',
      position: 'Compras',
      phone: '+504 9999-1111',
      email: 'ana@example.test',
    },
  )
})
