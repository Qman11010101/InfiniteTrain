using UdonSharp;
using UnityEngine;
using VRC.SDKBase;

[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class DeckAudio : UdonSharpBehaviour
{
    public Transform moving;
    public AudioSource body, hum, floor, roof, pressure, walls, distant, open, openHanging, lower, upper;
    public AudioSource[] latches;
    public float[] gripZ = { 44, 20, 12, -12, -20, -30 };
    [Tooltip("Where OA, OAH, MT and MTH begin and end along the route. Leave both at 0 for an area the route does not have.")]
    public float openStart, openEnd, abyssStart, abyssEnd, lowerStart, lowerEnd, upperStart, upperEnd;
    [Range(0f, 1f)] public float volume = .45f;
    private float previous;
    private bool ready;

    private void Start()
    {
        body.Play();
        hum.Play();
        floor.Play();
        roof.Play();
        pressure.Play();
        walls.Play();
        distant.Play();
        open.Play();
        openHanging.Play();
        lower.Play();
        upper.Play();
    }

    private float Zone(float z, float start, float end, float fadeIn, float fadeOut)
    {
        if (end <= start) return 0f;
        return Mathf.SmoothStep(0f, 1f, (z - start) / fadeIn)
            * Mathf.SmoothStep(1f, 0f, (z - end) / fadeOut);
    }

    private void LateUpdate()
    {
        VRCPlayerApi player = Networking.LocalPlayer;
        if (!Utilities.IsValid(player)) return;
        Vector3 head = player.GetTrackingData(VRCPlayerApi.TrackingDataType.Head).position;
        float distance = Vector3.Distance(head, transform.position);
        float outdoors = Mathf.SmoothStep(1f, 0f, (distance - 8f) / 6f);
        // Car 1 (Z 17..47) is in the open too: beside its walls on the catwalks, and above the walkway in its roof.
        bool car1 = head.z > 16f;
        if (car1)
            outdoors = Mathf.SmoothStep(0f, 1f, Mathf.Max(Mathf.Abs(head.x) - 3.1f, head.y - 5.75f) / .4f);
        // The rolling sounds come from the wheels nearby; nothing is audible while they move between the cars.
        MoveTo(floor.transform, car1 ? head.z - 4f : transform.position.z);
        MoveTo(roof.transform, car1 ? head.z - 4f : transform.position.z + 7.5f);
        float gain = volume * outdoors;
        float travel = -moving.localPosition.z;
        Mix(travel, head.z, gain);
    }

    private void MoveTo(Transform source, float z)
    {
        Vector3 position = source.position;
        position.z = z;
        source.position = position;
    }

    public void Mix(float travel, float listenerZ, float gain)
    {
        float z = travel + listenerZ;
        float oa = Zone(z, openStart, openEnd, 22f, 14f);
        float oah = Zone(z, abyssStart, abyssEnd, 22f, 14f);
        float mt = Zone(z, lowerStart, lowerEnd, 22f, 14f);
        float mth = Zone(z, upperStart, upperEnd, 22f, 14f);
        float outside = Mathf.Min(1f, oa + oah + mt + mth);
        float wallLoss = Zone(z, openStart, openEnd, 7f, 4f)
            + Zone(z, abyssStart, abyssEnd, 7f, 4f)
            + Zone(z, lowerStart, lowerEnd, 7f, 4f)
            + Zone(z, upperStart, upperEnd, 7f, 4f);
        wallLoss = Mathf.Min(1f, wallLoss);
        float airLoss = Zone(z, openStart, openEnd, 10f, 9f)
            + Zone(z, abyssStart, abyssEnd, 10f, 9f)
            + Zone(z, lowerStart, lowerEnd, 10f, 9f)
            + Zone(z, upperStart, upperEnd, 10f, 9f);
        airLoss = Mathf.Min(1f, airLoss);

        // The train hangs from the first suspended area to the end of the last one; OAH runs straight into MTH.
        float start = abyssEnd > abyssStart ? abyssStart : upperStart;
        float end = upperEnd > upperStart ? upperEnd : abyssEnd;
        float hanging = 0f;
        if (end > start)
        {
            for (int i = 0; i < gripZ.Length; i++)
            {
                float contact = travel + gripZ[i];
                float last = previous + gripZ[i];
                float attach = start - 164f; // where the pointed rail is wide enough to carry the wheels
                float detach = end + 164f;
                hanging += Zone(contact, attach, detach - 6f, 6f, 6f);
                latches[i].volume = gain;
                if (ready && travel > previous && travel - previous < 20f &&
                    ((last < attach && contact >= attach) || (last < detach && contact >= detach)))
                    latches[i].Play();
            }
            hanging /= gripZ.Length;
        }
        previous = travel;
        ready = true;
        body.volume = gain * (1f - .26f * outside);
        hum.volume = gain;
        floor.volume = gain * Mathf.Sqrt(1f - hanging);
        roof.volume = gain * Mathf.Sqrt(hanging);
        pressure.volume = gain * (1f - airLoss);
        walls.volume = gain * (1f - .85f * wallLoss - .15f * outside);
        open.volume = gain * oa;
        openHanging.volume = gain * oah;
        lower.volume = gain * mt;
        upper.volume = gain * mth;
        distant.volume = gain * (mt + mth);
    }
}
