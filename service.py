# Контекст: NotificationService.send_all_async() → параллельно email и SMS.

import asyncio

class NotificationService:
    async def send_email(self, email: str, msg: str):
        # имитация сетевого вызова
        await asyncio.sleep(0.1)
        return f"Email to {email} sent"

    async def send_sms(self, phone: str, msg: str):
        await asyncio.sleep(0.1)
        return f"SMS to {phone} sent"

    async def send_all_async(self, email: str, phone: str, msg: str):
        try:
            email_task = self.send_email(email, msg)
            sms_task = self.send_sms(phone, msg)
            results = await asyncio.gather(email_task, sms_task, return_exceptions=True)
            return {"email": results[0], "sms": results[1]}
        except Exception as e:
            return {"error": str(e)}