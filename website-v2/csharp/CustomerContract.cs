// Companion contract/tests only. No second production backend until a real .NET service is justified.
namespace KingsShop.Contracts;
public sealed record CustomerIdentity(string CustomerId, long TelegramId, string? Username, DateTimeOffset CreatedAt);
public sealed record AbuseDecision(bool Allowed, int RetryAfterSeconds, bool ChallengeRequired);
public static class CustomerId { public static string FromTelegram(long telegramId) => $"KS-{telegramId}"; }
