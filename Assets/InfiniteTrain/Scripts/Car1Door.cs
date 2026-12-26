using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

[UdonBehaviourSyncMode(BehaviourSyncMode.Manual)]
public class Car1Door : UdonSharpBehaviour
{
    [Tooltip("Its pivot is the hinge. The side of the car it stands on decides which way it swings.")]
    public Transform leaf;
    public AudioSource openSound, closeSound;
    [Tooltip("Blocks the doorway until the door is opened. It takes the clicks either way.")]
    public Collider doorway;

    private const float OpenAngle = 90f;
    [UdonSynced] private bool open;
    private float angle;
    private bool moving;

    public override void Interact()
    {
        Networking.SetOwner(Networking.LocalPlayer, gameObject);
        open = !open;
        RequestSerialization();
        StartMoving();
    }

    public override void OnDeserialization()
    {
        StartMoving();
    }

    private void StartMoving()
    {
        doorway.isTrigger = open;
        if (moving) return;
        moving = true;
        _MoveDoor();
    }

    public void _MoveDoor()
    {
        float target = open ? OpenAngle : 0f;
        float before = angle;
        angle = Mathf.MoveTowards(angle, target, 100f * Time.deltaTime);
        leaf.localRotation = Quaternion.Euler(0f, angle * Mathf.Sign(leaf.localPosition.x), 0f);
        // The latch lets go only from the frame, and the leaf lands only when it gets back to it.
        if (before == 0f && angle > 0f) openSound.Play();
        if (before > 0f && angle == 0f) closeSound.Play();
        moving = angle != target;
        if (moving) SendCustomEventDelayedFrames(nameof(_MoveDoor), 1);
    }
}
