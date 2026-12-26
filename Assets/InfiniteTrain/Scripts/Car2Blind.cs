using UdonSharp;
using UnityEngine;

[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class Car2Blind : UdonSharpBehaviour
{
    public Transform shade;
    public Transform rail;

    private const float OpenLength = .05f;
    private const float ClosedLength = 1.22f;
    private float length = OpenLength;
    private bool closed;
    private bool moving;

    public override void Interact()
    {
        closed = !closed;
        if (moving) return;
        moving = true;
        _MoveBlind();
    }

    public void _MoveBlind()
    {
        Advance(Time.deltaTime);
        if (moving) SendCustomEventDelayedFrames(nameof(_MoveBlind), 1);
    }

    private void Advance(float deltaTime)
    {
        float target = closed ? ClosedLength : OpenLength;
        length = Mathf.MoveTowards(length, target, 1.6f * deltaTime);
        Vector3 scale = shade.localScale;
        scale.y = length;
        shade.localScale = scale;
        shade.localPosition = Vector3.down * (length * .5f);
        Vector3 position = rail.localPosition;
        position.y = -length;
        rail.localPosition = position;
        moving = length != target;
    }
}

