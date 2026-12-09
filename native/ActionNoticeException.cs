using System;

internal sealed class ActionNoticeException : InvalidOperationException {
    internal ActionNoticeException(string message) : base(message) {}
}
