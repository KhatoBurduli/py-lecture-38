# notes/tests/test_notes_api.py
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from django.test import TestCase
from .models import Note


class NoteApiTests(TestCase):
    """Tests for the Notes API"""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='testuser', password='testpass123')
        self.client.force_authenticate(user=self.user)
        self.base_url = '/api/notes/'

    def test_list_notes_for_authenticated_user(self):
        """Authenticated user should get only their own notes"""
        Note.objects.create(title='Note 1', body='Body 1', user=self.user)
        Note.objects.create(title='Note 2', body='Body 2', user=self.user)
        other_user = User.objects.create_user(username='other', password='pass123')
        Note.objects.create(title='Other Note', body='Not yours', user=other_user)

        res = self.client.get(self.base_url)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 2)
        titles = [note['title'] for note in res.data]
        self.assertIn('Note 1', titles)
        self.assertNotIn('Other Note', titles)

    def test_create_note(self):
        """Test that authenticated user can create a note"""
        payload = {'title': 'New Note', 'body': 'Some content'}
        res = self.client.post(self.base_url, payload)

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        note = Note.objects.get(id=res.data['id'])
        self.assertEqual(note.title, payload['title'])
        self.assertEqual(note.user, self.user)

    def test_get_single_note(self):
        """Test retrieving a single note by ID"""
        note = Note.objects.create(title='Detail', body='Details here', user=self.user)
        url = f'{self.base_url}{note.id}/'

        res = self.client.get(url)

        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['title'], note.title)

    def test_update_note(self):
        """Test partially updating a note"""
        note = Note.objects.create(title='Old Title', body='Body', user=self.user)
        url = f'{self.base_url}{note.id}/'
        payload = {'title': 'Updated Title'}

        res = self.client.patch(url, payload)

        self.assertEqual(res.status_code, status.HTTP_202_ACCEPTED)
        note.refresh_from_db()
        self.assertEqual(note.title, payload['title'])

    def test_delete_note(self):
        """Test deleting a note"""
        note = Note.objects.create(title='Delete Me', body='Body', user=self.user)
        url = f'{self.base_url}{note.id}/'

        res = self.client.delete(url)

        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Note.objects.filter(id=note.id).exists())

    def test_unauthenticated_cannot_access_notes(self):
        """Unauthenticated users should not access notes"""
        self.client.force_authenticate(user=None)
        res = self.client.get(self.base_url)

        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_cannot_access_others_note_detail(self):
        """Make sure user cannot see another user's note detail"""
        other_user = User.objects.create_user(username='other', password='pass123')
        other_note = Note.objects.create(title='Secret', body='Private', user=other_user)
        url = f'{self.base_url}{other_note.id}/'

        res = self.client.get(url)
        # Currently your view does not filter by user, so this will pass (200)
        # Ideally you want 404 or 403
        self.assertIn(res.status_code, [status.HTTP_404_NOT_FOUND, status.HTTP_403_FORBIDDEN],
                      f"Got {res.status_code}: you should restrict access in NoteSingletonView")
