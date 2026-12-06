"""The installed policy sees the public channel, its state and its own observations."""
def needs_probe(arm, channel, choices):
    if arm == "learned":
        return choices[channel]
    return arm == "always" or (arm == "channel" and channel == "relay")
