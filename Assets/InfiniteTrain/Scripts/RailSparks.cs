using UdonSharp;
using UnityEngine;

// Throws sparks where the train changes between the floor rails and the hung rails, one group of wheels after another.
[UdonBehaviourSyncMode(BehaviourSyncMode.None)]
public class RailSparks : UdonSharpBehaviour
{
    public Transform moving;
    [Tooltip("One for each group of wheels, standing where they touch the rail.")]
    public ParticleSystem[] sparks;
    [Tooltip("Where along the route each of them touches or leaves its rail: on the way out of ST, and on the way back.")]
    public float[] outward, back;

    private float[] sparkZ;
    private float previous;

    private void Start()
    {
        sparkZ = new float[sparks.Length];
        for (int i = 0; i < sparks.Length; i++) sparkZ[i] = sparks[i].transform.position.z;
        previous = -moving.localPosition.z;
    }

    private void Update()
    {
        float travel = -moving.localPosition.z;
        float last = previous;
        previous = travel;
        if (travel <= last || travel - last > 20f) return; // the loop came round, or a late joiner jumped into place
        for (int i = 0; i < sparks.Length; i++)
        {
            float from = last + sparkZ[i], to = travel + sparkZ[i];
            if ((from < outward[i] && to >= outward[i]) || (from < back[i] && to >= back[i])) sparks[i].Play();
        }
    }
}
