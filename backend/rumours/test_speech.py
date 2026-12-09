import io
import wave
from unittest import mock, skipUnless
from uuid import uuid4

import numpy as np
from django.conf import settings
from django.core.cache import cache
from django.test import Client, SimpleTestCase, TestCase, override_settings

from accounts.models import INITIAL_ORGANISATION, Organisation, User
from accounts.staff_sessions import VERIFIED
from staff.test_support import bind_staff_session

from . import approved_audio, speech
from .models import ApprovedAudio, Claim

ANSWER = "Voting has not moved. Polls open on the scheduled date."
YORUBA_ANSWER = "Ìdìbò kò yí padà."
HAUSA_ANSWER = "Ba a canza ranar zabe ba."


class FakeSynthesiser:
    """Voices English and Yoruba like the real engine, with a few bytes instead of speech."""

    def __init__(self):
        self.calls = []

    def synthesise(self, text, language):
        self.calls.append((text, language))
        return f"audio:{language}:{text}".encode("utf-8") if language in speech.VOICE_FOLDERS else None


class ChunkingTests(SimpleTestCase):
    def test_sentences_become_separate_chunks(self):
        self.assertEqual(speech.chunks("Voting has not moved. Polls open on time!\nCheck again."),
                         ["Voting has not moved.", "Polls open on time!", "Check again."])

    def test_long_sentences_are_cut_at_spaces(self):
        sentence = " ".join(["election"] * 60)
        pieces = speech.chunks(sentence)
        self.assertGreater(len(pieces), 1)
        self.assertTrue(all(len(piece) <= speech.MAX_CHUNK_CHARACTERS for piece in pieces))
        self.assertEqual(" ".join(pieces), sentence)

    def test_wav_bytes_is_a_mono_16_bit_file_at_the_voice_rate(self):
        with wave.open(io.BytesIO(speech.wav_bytes(np.array([0.0, 0.5, -1.5]), 16000))) as file:
            self.assertEqual((file.getnchannels(), file.getsampwidth(), file.getframerate()), (1, 2, 16000))
            self.assertEqual(file.readframes(3), np.array([0, 16383, -32767], dtype="<i2").tobytes())


class SynthesiserTests(SimpleTestCase):
    def setUp(self):
        speech.load_synthesiser.cache_clear()
        self.addCleanup(speech.load_synthesiser.cache_clear)

    @override_settings(RUMOUR_SPEECH_DIR="")
    def test_no_model_folder_means_no_speech(self):
        self.assertIsNone(speech.load_synthesiser())

    @override_settings(RUMOUR_SPEECH_DIR="/nonexistent/speech-model")
    def test_languages_without_an_installed_voice_are_not_spoken(self):
        synthesiser = speech.load_synthesiser()
        for language in ("en", "yo", "ha", "ig", "pcm"):
            self.assertFalse(synthesiser.speaks(language))
            self.assertIsNone(synthesiser.synthesise(ANSWER, language))

    def test_only_english_and_yoruba_have_voices(self):
        self.assertEqual(set(speech.VOICE_FOLDERS), {"en", "yo"})


class AudioTestCase(TestCase):
    url = "/api/v1/rumours/claims"

    @classmethod
    def setUpTestData(cls):
        cls.organisation, _ = Organisation.objects.get_or_create(pk=INITIAL_ORGANISATION, defaults={"name": "Public Org"})

    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.fake = FakeSynthesiser()
        patcher = mock.patch.object(approved_audio, "load_synthesiser", return_value=self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)

    def staff_client(self, email):
        user = User.objects.create_user(email, role="coordinator")
        client = Client()
        client.force_login(user)
        session = client.session
        session[VERIFIED] = True
        session.save()
        bind_staff_session(session, user)
        return client

    def claim(self, status="response_approved", organisation=None, response=None):
        return Claim.objects.create(
            organisation=organisation or self.organisation, text="Voting moved to Saturday", seen_on="whatsapp",
            language="en", harm={"score": 0.5, "level": "medium", "reasons": []},
            check_worthiness={"score": 0.5, "level": "medium", "reasons": []}, status=status,
            response=response or {"text": ANSWER, "language": "en", "approved_at": "2026-12-09T10:00:00+01:00"},
        )

    def audio_url(self, claim, language="en"):
        return f"/api/v1/public/check/{claim.pk}/audio/{language}"


class GenerationOnApprovalTests(AudioTestCase):
    def approve(self, text=ANSWER, language="en"):
        drafter, approver = self.staff_client("drafter@example.org"), self.staff_client("approver@example.org")
        claim_id = drafter.post(
            self.url, {"text": "Voting moved to Saturday", "seen_on": "whatsapp", "language": "en"},
            content_type="application/json", HTTP_IDEMPOTENCY_KEY=str(uuid4()),
        ).json()["id"]
        drafter.put(f"{self.url}/{claim_id}/response", {"text": text, "version": 0, "language": language},
                    content_type="application/json")
        with self.captureOnCommitCallbacks(execute=True):
            approved = approver.post(
                f"{self.url}/{claim_id}/response/approve", {"version": 1}, content_type="application/json",
                HTTP_IDEMPOTENCY_KEY=str(uuid4()),
            )
        self.assertEqual(approved.json()["status"], "response_approved")
        return claim_id

    def test_approval_stores_audio_for_the_approved_text(self):
        claim_id = self.approve()
        stored = ApprovedAudio.objects.get()
        self.assertEqual(str(stored.claim_id), claim_id)
        self.assertEqual((stored.language, bytes(stored.audio)), ("en", f"audio:en:{ANSWER}".encode()))
        self.assertEqual(stored.organisation_id, self.organisation.pk)
        self.assertEqual(stored.text_digest, approved_audio.text_digest(ANSWER))

    def test_drafting_alone_makes_no_audio(self):
        drafter = self.staff_client("drafter@example.org")
        claim_id = drafter.post(
            self.url, {"text": "Voting moved to Saturday", "seen_on": "whatsapp", "language": "en"},
            content_type="application/json", HTTP_IDEMPOTENCY_KEY=str(uuid4()),
        ).json()["id"]
        drafter.put(f"{self.url}/{claim_id}/response", {"text": ANSWER, "version": 0, "language": "en"},
                    content_type="application/json")
        self.assertEqual(self.fake.calls, [])
        self.assertFalse(ApprovedAudio.objects.exists())

    def test_a_language_without_a_voice_gets_no_audio(self):
        self.approve(HAUSA_ANSWER, "ha")
        self.assertFalse(ApprovedAudio.objects.exists())

    def test_every_voiced_translation_gets_audio(self):
        claim = self.claim(response={
            "text": ANSWER, "language": "en", "translations": {"yo": YORUBA_ANSWER, "ha": HAUSA_ANSWER, "ig": ""},
        })
        approved_audio.generate_audio(claim.pk)
        self.assertEqual(set(ApprovedAudio.objects.values_list("language", flat=True)), {"en", "yo"})

    def test_a_failing_engine_is_logged_and_does_not_block_other_languages(self):
        claim = self.claim(response={"text": ANSWER, "language": "en", "translations": {"yo": YORUBA_ANSWER}})
        real = self.fake.synthesise

        def fail_for_english(text, language):
            if language == "en":
                raise RuntimeError("engine crashed")
            return real(text, language)

        self.fake.synthesise = fail_for_english
        with self.assertLogs("rumours.approved_audio", "ERROR"):
            approved_audio.generate_audio(claim.pk)
        self.assertEqual(list(ApprovedAudio.objects.values_list("language", flat=True)), ["yo"])

    def test_approving_again_replaces_the_audio(self):
        claim = self.claim()
        approved_audio.generate_audio(claim.pk)
        claim.response["text"] = "Voting is on the scheduled date."
        claim.save()
        approved_audio.generate_audio(claim.pk)
        self.assertEqual(ApprovedAudio.objects.count(), 1)
        self.assertEqual(bytes(ApprovedAudio.objects.get().audio), b"audio:en:Voting is on the scheduled date.")

    @override_settings(RUMOUR_SPEECH_DIR="")
    def test_feature_is_off_when_no_model_folder_is_set(self):
        speech.load_synthesiser.cache_clear()
        self.addCleanup(speech.load_synthesiser.cache_clear)
        with mock.patch.object(approved_audio, "load_synthesiser", speech.load_synthesiser):
            self.approve()
        self.assertFalse(ApprovedAudio.objects.exists())
        claim = Claim.objects.get()
        body = self.client.get("/api/v1/public/check", {"q": "Voting moved to Saturday", "lang": "en"}).json()
        self.assertEqual(body["claim_ref"], str(claim.pk))
        self.assertNotIn("audio_url", body["response"])


class PublicAudioTests(AudioTestCase):
    def test_serves_audio_of_an_approved_claim(self):
        claim = self.claim()
        approved_audio.generate_audio(claim.pk)
        response = self.client.get(self.audio_url(claim))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "audio/wav")
        self.assertEqual(response.content, f"audio:en:{ANSWER}".encode())

    def test_refuses_an_unapproved_claim_even_if_audio_exists(self):
        claim = self.claim(status="response_draft")
        ApprovedAudio.objects.create(
            organisation=self.organisation, claim=claim, language="en", audio=b"x",
            text_digest=approved_audio.text_digest(ANSWER),
        )
        self.assertEqual(self.client.get(self.audio_url(claim)).status_code, 404)

    def test_refuses_another_organisations_claim(self):
        other = Organisation.objects.create(name="Other Org")
        claim = self.claim(organisation=other)
        ApprovedAudio.objects.create(
            organisation=other, claim=claim, language="en", audio=b"x",
            text_digest=approved_audio.text_digest(ANSWER),
        )
        self.assertEqual(self.client.get(self.audio_url(claim)).status_code, 404)

    def test_refuses_a_language_with_no_audio_and_unknown_claims(self):
        claim = self.claim()
        approved_audio.generate_audio(claim.pk)
        self.assertEqual(self.client.get(self.audio_url(claim, "ha")).status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/public/check/{uuid4()}/audio/en").status_code, 404)

    def test_is_rate_limited(self):
        claim = self.claim()
        with mock.patch("rumours.public_views.rate_limit", return_value=30):
            response = self.client.get(self.audio_url(claim))
        self.assertEqual(response.status_code, 429)

    def test_only_get_is_allowed(self):
        self.assertEqual(self.client.post(self.audio_url(self.claim()), {}, content_type="application/json").status_code, 405)

    def test_check_offers_the_audio_for_the_text_it_shows(self):
        claim = self.claim()
        approved_audio.generate_audio(claim.pk)
        body = self.client.get("/api/v1/public/check", {"q": "Voting moved to Saturday", "lang": "en"}).json()
        self.assertEqual(body["response"]["audio_url"], self.audio_url(claim))

    def test_check_offers_no_audio_for_text_that_was_not_voiced(self):
        claim = self.claim(response={
            "text": ANSWER, "language": "en", "translations": {"pcm": "Voting still dey on the normal day."},
        })
        approved_audio.generate_audio(claim.pk)
        body = self.client.get("/api/v1/public/check", {"q": "Voting moved to Saturday", "lang": "pcm"}).json()
        self.assertEqual(body["response"]["language"], "pcm")
        self.assertNotIn("audio_url", body["response"])

    def test_check_offers_no_audio_when_the_answer_changed_after_it_was_voiced(self):
        claim = self.claim()
        approved_audio.generate_audio(claim.pk)
        claim.response["text"] = "A different answer."
        claim.save()
        body = self.client.get("/api/v1/public/check", {"q": "Voting moved to Saturday", "lang": "en"}).json()
        self.assertNotIn("audio_url", body["response"])


@skipUnless(settings.RUMOUR_SPEECH_DIR, "set RUMOUR_SPEECH_DIR to run against the real voices")
class RealVoiceTests(SimpleTestCase):
    def setUp(self):
        speech.load_synthesiser.cache_clear()
        self.addCleanup(speech.load_synthesiser.cache_clear)

    def test_english_and_yoruba_answers_become_audible_audio(self):
        synthesiser = speech.load_synthesiser()
        for language, text in (("en", ANSWER), ("yo", YORUBA_ANSWER)):
            with wave.open(io.BytesIO(synthesiser.synthesise(text, language))) as file:
                samples = np.frombuffer(file.readframes(file.getnframes()), dtype="<i2")
                self.assertGreater(file.getnframes() / file.getframerate(), 1.0)
                self.assertGreater(np.sqrt(np.mean(samples.astype(float) ** 2)), 300)

    def test_hausa_is_not_voiced(self):
        self.assertIsNone(speech.load_synthesiser().synthesise(HAUSA_ANSWER, "ha"))
