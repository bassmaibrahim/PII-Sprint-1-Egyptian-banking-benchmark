# Larger GPU (L4 24 GB / A100 40-80 GB) overrides

Same experiment, faster. Keep the effective batch size at 16 and keep fp16 vs bf16 identical for both runs.

    python dpl_01_lora_prep/scripts/run_training.py --name full --config dpl_01_lora_prep/configs/full_finetuning.yaml \
        --override per_device_train_batch_size=8 gradient_accumulation_steps=2 per_device_eval_batch_size=8
    # A100/L4 support bf16: replace fp16=true with  bf16=true fp16=false  for BOTH runs.

Record every override in `results/experiment_metadata.json` (the notebook does this automatically).
