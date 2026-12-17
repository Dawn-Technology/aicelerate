<?php

function formatOrderDate(DateTimeImmutable $date): string
{
    return $date->format('m/d/Y');
}
