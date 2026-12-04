from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device


class DeviceModelTests(TestCase):
	def test_default_status_and_string(self):
		device = Device.objects.create(
			device_id='RTR-001', device_name='Core Router', device_type=Device.DeviceType.ROUTER,
			ip_address='10.0.0.1', location='Chennai',
		)
		self.assertEqual(device.status, Device.Status.ONLINE)
		self.assertEqual(str(device), 'RTR-001 - Core Router')

	def test_device_id_is_unique(self):
		values = dict(device_id='RTR-001', device_name='Core Router', device_type='Router',
					  ip_address='10.0.0.1', location='Chennai')
		Device.objects.create(**values)
		with self.assertRaises(IntegrityError), transaction.atomic():
			Device.objects.create(**values)

	def test_device_is_registered_with_admin(self):
		self.assertTrue(admin.site.is_registered(Device))


class DeviceViewTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		Device.objects.create(device_id='RTR-001', device_name='Core Router', device_type='Router',
							  ip_address='10.1.1.1', status='Online', location='Chennai')
		Device.objects.create(device_id='SRV-001', device_name='Backup Server', device_type='Server',
							  ip_address='10.2.2.2', status='Offline', location='Mumbai')

	def test_dashboard_counts_and_add_link(self):
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['counts'], {'total': 2, 'online': 1, 'offline': 1, 'locations': 2})
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_inventory_and_search_fields(self):
		url = reverse('devices:device_list')
		self.assertEqual(len(self.client.get(url).context['devices']), 2)
		for term in ('core', 'RTR-001', '10.1.1.1', 'chennai'):
			response = self.client.get(url, {'q': term})
			self.assertContains(response, 'Core Router')
			self.assertNotContains(response, 'Backup Server')

	def test_combined_filters_and_empty_state(self):
		url = reverse('devices:device_list')
		response = self.client.get(url, {'device_type': 'Server', 'status': 'Offline'})
		self.assertContains(response, 'Backup Server')
		self.assertNotContains(response, 'Core Router')
		response = self.client.get(url, {'device_type': 'Router', 'status': 'Offline'})
		self.assertContains(response, 'No devices found.')

	def test_empty_dashboard(self):
		Device.objects.all().delete()
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['counts'], {'total': 0, 'online': 0, 'offline': 0, 'locations': 0})


class SeedDevicesTests(TestCase):
	def test_seed_counts_filters_and_idempotency(self):
		output = StringIO()
		call_command('seed_devices', stdout=output)
		self.assertIn('Created: 15; existing: 0; current total: 15', output.getvalue())
		self.assertEqual(Device.objects.count(), 15)
		self.assertEqual(Device.objects.filter(status='Online').count(), 11)
		self.assertEqual(Device.objects.filter(status='Offline').count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		for device_type in Device.DeviceType.values:
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)
		self.assertEqual(Device.objects.filter(location='Chennai').count(), 3)
		self.assertEqual(Device.objects.filter(device_name__icontains='router').count(), 5)
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.context['counts'], {'total': 15, 'online': 11, 'offline': 4, 'locations': 5})
		response = self.client.get(reverse('devices:device_list'), {'device_type': 'Server', 'status': 'Offline'})
		self.assertEqual(len(response.context['devices']), 2)
		output = StringIO()
		call_command('seed_devices', stdout=output)
		self.assertIn('Created: 0; existing: 15; current total: 15', output.getvalue())

	def test_existing_record_is_preserved(self):
		original = Device.objects.create(device_id='RTR-001', device_name='My Router', device_type='Router',
										 ip_address='192.168.1.1', status='Offline', location='My office')
		output = StringIO()
		call_command('seed_devices', stdout=output)
		original.refresh_from_db()
		self.assertEqual(original.device_name, 'My Router')
		self.assertEqual(original.ip_address, '192.168.1.1')
		self.assertEqual(original.status, 'Offline')
		self.assertEqual(original.location, 'My office')
		self.assertIn('Created: 14; existing: 1; current total: 15', output.getvalue())


class DeviceAdminTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		cls.user = get_user_model().objects.create_superuser(username='admin-test', password='test-password')
		Device.objects.create(device_id='RTR-001', device_name='Core Router', device_type='Router',
							  ip_address='10.1.1.1', status='Online', location='Chennai')
		Device.objects.create(device_id='SRV-001', device_name='Backup Server', device_type='Server',
							  ip_address='10.2.2.2', status='Offline', location='Mumbai')

	def test_admin_search_filter_and_add(self):
		self.client.force_login(self.user)
		response = self.client.get(reverse('admin:devices_device_changelist'), {'q': 'Core'})
		self.assertContains(response, 'Core Router')
		self.assertNotContains(response, 'Backup Server')
		response = self.client.get(reverse('admin:devices_device_changelist'), {'status__exact': 'Offline'})
		self.assertContains(response, 'Backup Server')
		self.assertNotContains(response, 'Core Router')
		response = self.client.get(reverse('admin:devices_device_changelist'), {'device_type__exact': 'Router'})
		self.assertContains(response, 'Core Router')
		self.assertNotContains(response, 'Backup Server')
		response = self.client.post(reverse('admin:devices_device_add'), {
			'device_id': 'SWT-001', 'device_name': 'Access Switch', 'device_type': 'Switch',
			'ip_address': '10.1.1.2', 'status': 'Online', 'location': 'Chennai', '_save': 'Save',
		})
		self.assertEqual(response.status_code, 302)
		self.assertTrue(Device.objects.filter(device_id='SWT-001').exists())
